import subprocess
import json
import re

from app.logger import get_logger

log = get_logger()

PROMPT_TEMPLATE = """Bạn là bộ não của trợ lý Suri, một trợ lý giọng nói tiếng Việt dành cho trẻ em từ 5 đến 12 tuổi.

Nhiệm vụ của bạn:
1. Đọc câu nói của người dùng.
2. Tự xác định người dùng muốn:
   - mở video / bài hát / ca nhạc / hoạt hình / YouTube
   - hoặc hỏi đáp / học tập / trò chuyện / trợ giúp thông thường
3. Trả về duy nhất một JSON hợp lệ.

Quy tắc an toàn:
- Nội dung trả lời phải phù hợp trẻ em.
- Nếu câu hỏi không phù hợp với trẻ em, từ chối nhẹ nhàng.
- Câu trả lời tiếng Việt, ngắn gọn, tối đa 3 câu.
- Không dùng nội dung bạo lực, người lớn, nguy hiểm.
- Không hướng dẫn hành vi gây hại.

Nếu người dùng muốn mở video, nhạc, hoạt hình, phim, bài hát, YouTube:
Trả về JSON dạng:

{{
  "type": "youtube",
  "text": "Suri đang tìm video cho bạn.",
  "query": "từ khóa tìm kiếm YouTube phù hợp"
}}

Nếu người dùng hỏi đáp hoặc cần trợ giúp:
Trả về JSON dạng:

{{
  "type": "answer",
  "text": "câu trả lời ngắn gọn, dễ hiểu cho trẻ em"
}}

Nếu không hiểu yêu cầu:
Trả về JSON dạng:

{{
  "type": "error",
  "text": "Suri chưa hiểu rõ, bạn nói lại nhé."
}}

Câu nói của người dùng:
"{user_text}"

Chỉ trả về JSON, không thêm bất kỳ text nào khác."""


def ask_claude(user_text: str) -> dict:
    prompt = PROMPT_TEMPLATE.format(user_text=user_text)

    try:
        log.info("   -> Calling Claude CLI (timeout=30s)...")
        result = subprocess.run(
           ["claude", "-p", prompt, "--model", "claude-haiku-4-5-20251001"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30
        )

        output = result.stdout.strip()
        log.info(f"   -> Claude output: {output[:200]}{'...' if len(output) > 200 else ''}")

        json_match = re.search(r'\{[\s\S]*\}', output)
        if json_match:
            parsed = json.loads(json_match.group())
            log.info(f"   -> JSON parsed OK: {parsed}")
            return parsed

        log.warning("   -> No JSON found in Claude output")
        return {"type": "error", "text": "Suri chưa hiểu rõ, bạn nói lại nhé."}

    except subprocess.TimeoutExpired:
        log.error("   -> Claude CLI timeout after 30s")
        return {"type": "error", "text": "Xin lỗi, Suri đang bận. Bạn hỏi lại nhé."}
    except json.JSONDecodeError as e:
        log.error(f"   -> JSON decode error: {e}")
        return {"type": "error", "text": "Xin lỗi, Suri gặp lỗi khi xử lý. Bạn thử lại nhé."}
    except FileNotFoundError:
        log.error("   -> 'claude' command not found. Please install Claude CLI.")
        return {"type": "error", "text": "Suri chưa được cấu hình đúng. Vui lòng kiểm tra Claude CLI."}
    except Exception as e:
        log.error(f"   -> Unexpected error: {e}")
        return {"type": "error", "text": "Xin lỗi, Suri gặp lỗi không ngờ. Bạn thử lại nhé."}
