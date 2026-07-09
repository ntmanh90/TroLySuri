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


def _run_claude(prompt: str) -> dict | None:
    """Gọi claude CLI, regex lấy khối {...} đầu tiên trong stdout. None nếu lỗi/không có JSON."""
    try:
        log.info("   -> Calling Claude CLI (timeout=30s)...")
        result = subprocess.run(
            ["claude", "-p", prompt, "--model", "claude-haiku-4-5-20251001"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        output = result.stdout.strip()
        log.info(f"   -> Claude output: {output[:200]}{'...' if len(output) > 200 else ''}")
        json_match = re.search(r'\{[\s\S]*\}', output)
        if json_match:
            parsed = json.loads(json_match.group())
            log.info(f"   -> JSON parsed OK: {parsed}")
            return parsed
        log.warning("   -> No JSON found in Claude output")
        return None
    except subprocess.TimeoutExpired:
        log.error("   -> Claude CLI timeout after 30s")
        return None
    except json.JSONDecodeError as e:
        log.error(f"   -> JSON decode error: {e}")
        return None
    except FileNotFoundError:
        log.error("   -> 'claude' command not found. Please install Claude CLI.")
        return None
    except Exception as e:
        log.error(f"   -> Unexpected error: {e}")
        return None


def ask_claude(user_text: str) -> dict:
    parsed = _run_claude(PROMPT_TEMPLATE.format(user_text=user_text))
    if parsed is None:
        return {"type": "error", "text": "Suri chưa hiểu rõ, bạn nói lại nhé."}
    return parsed


CHOOSE_PROMPT_TEMPLATE = """Bạn là bộ não điều hướng của trợ lý Suri cho trẻ em. Bé đang ở màn hình giải trí, mức hiện tại là "{level}" ({level_desc}).

Đây là danh sách lựa chọn đang hiển thị (mỗi dòng: số thứ tự - tên):
{options}

Bé vừa nói: "{user_text}"

Nhiệm vụ: xác định bé muốn chọn mục nào trong danh sách. Bé có thể nói theo SỐ ("số hai", "thứ 3", "cái số 1") hoặc theo TÊN/MÔ TẢ gần đúng (ví dụ nói "con mèo" để chọn video có chữ "mèo").

Trả về DUY NHẤT một JSON hợp lệ:
- Nếu chọn được một mục: {{"action": "select", "number": <số thứ tự trong danh sách>, "text": "câu xác nhận ngắn, vui, cho trẻ em"}}
- Nếu bé muốn quay lại danh sách chủ đề: {{"action": "back", "text": "Quay lại chọn chủ đề nhé!"}}
- Nếu không hiểu hoặc không khớp mục nào: {{"action": "unknown", "text": "Suri chưa hiểu rõ, con nói lại tên hoặc số nhé."}}

Chỉ trả về JSON, không thêm bất kỳ chữ nào khác."""

_LEVEL_DESC = {
    "topics": "danh sách các CHỦ ĐỀ",
    "videos": "danh sách các VIDEO trong một chủ đề",
}


REMINDER_PROMPT_TEMPLATE = """Bạn là Suri, trợ lý giọng nói thân thiện cho bé {ten} (5–12 tuổi).
Viết MỘT lời nhắc ngắn (1–2 câu), tiếng Việt, ấm áp, dễ thương, phù hợp trẻ em.

Ngữ cảnh:
- Bé: {ten}
- Buổi học: {buoi}{mon_clause}
- Tình huống: {situation}
- Giọng cần dùng: {tone}

Yêu cầu:
- Xưng "con" với bé, không cứng nhắc, không doạ nạt thái quá.
- Không lặp máy móc; nói tự nhiên như người thân nhắc.
- Tối đa 2 câu.

Chỉ trả về DUY NHẤT một JSON hợp lệ: {{"text": "lời nhắc cho bé"}}
Không thêm bất kỳ chữ nào khác."""

_TONE_DESC = {
    "gentle": "NHẸ NHÀNG, vui vẻ, khích lệ",
    "firm": "RÕ RÀNG, dứt khoát nhưng vẫn thương",
    "urgent": "NGHIÊM, khẩn trương nhưng vẫn yêu thương; có thể nhắc rằng sắp báo cho bố/mẹ",
}


def generate_reminder(ctx: dict) -> str | None:
    """Sinh một câu nhắc động theo ngữ cảnh + giọng (level). Trả str hoặc None nếu lỗi.

    ctx: {ten, buoi, mon, situation, level}. Degrade an toàn (không raise).
    """
    mon = (ctx.get("mon") or "").strip()
    prompt = REMINDER_PROMPT_TEMPLATE.format(
        ten=ctx.get("ten", "con"),
        buoi=ctx.get("buoi", "buổi học"),
        mon_clause=f", môn {mon}" if mon else "",
        situation=ctx.get("situation", "đã tới giờ học mà bé chưa bắt đầu"),
        tone=_TONE_DESC.get(ctx.get("level", "gentle"), _TONE_DESC["gentle"]),
    )
    parsed = _run_claude(prompt)
    if not parsed:
        return None
    text = (parsed.get("text") or "").strip()
    return text or None


def choose_entertainment(user_text: str, options: list[dict], level: str) -> dict:
    """Map câu nói của bé → lựa chọn trong danh sách đánh số.

    options: [{number, name}]. Trả {action: select|back|unknown, number?, text}.
    Degrade an toàn (không raise) nếu claude CLI lỗi/thiếu.
    """
    if not (user_text or "").strip():
        return {"action": "unknown", "text": "Suri chưa nghe rõ, con nói lại nhé."}

    lines = "\n".join(f"{o['number']} - {o['name']}" for o in options) or "(trống)"
    prompt = CHOOSE_PROMPT_TEMPLATE.format(
        level=level,
        level_desc=_LEVEL_DESC.get(level, level),
        options=lines,
        user_text=user_text.strip(),
    )
    parsed = _run_claude(prompt)
    if parsed is None or "action" not in parsed:
        return {"action": "unknown", "text": "Suri chưa hiểu rõ, con nói lại tên hoặc số nhé."}
    return parsed
