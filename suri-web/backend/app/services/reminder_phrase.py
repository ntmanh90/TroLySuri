"""Sinh câu nhắc động bằng AI (Claude CLI) + cache theo mức giọng.

Để trang bé luôn nhanh: AI CHỈ được gọi từ watchdog nền (`reminder_scheduler.tick`,
qua `asyncio.to_thread` để không chặn event loop) rồi cache. `active_for` chỉ đọc cache.

Cache khoá theo (child, session, case, level) với level ∈ {gentle, firm, urgent}:
- cùng level → cùng câu (không sinh lại, không reng lại liên tục);
- đổi level (leo thang) → câu mới. Cache tự xoá theo ngày.

Nếu AI lỗi/tắt → trả câu tĩnh (fallback) đã cấu hình, không bao giờ treo.
"""
from datetime import date

from app.services import claude_client
from app.services import session_service as ss

# (child, session, case, level) -> text
_cache: dict[tuple, str] = {}
_cache_date: date | None = None


def _reset_if_new_day():
    global _cache, _cache_date
    today = date.today()
    if _cache_date != today:
        _cache_date = today
        _cache = {}


def tone_for(count: int, max_reminders: int) -> str:
    """Mức giọng theo số lần đã nhắc: nhẹ → rõ → khẩn."""
    if count >= max(1, max_reminders) - 1:
        return "urgent"
    if count >= 1:
        return "firm"
    return "gentle"


def _situation(case: str, buoc: str) -> str:
    if case == "prepare":
        return "sắp đến giờ học, bé chưa bắt đầu"
    if case == "not_started":
        return "đã đến giờ học mà bé vẫn chưa bắt đầu"
    if case.startswith("step"):
        return f"bé đang làm {buoc or 'bài'} quá lâu mà chưa xong"
    return "đã tới giờ học mà bé chưa bắt đầu"


def _context(child: str, due: dict, level: str) -> dict:
    session = due.get("session", "")
    subj = ss.get_first_lesson_subject(session)
    return {
        "ten": ss.get_learner().get("name", child),
        "buoi": ss.get_session_label(session),
        "mon": ss.get_subject_label(subj) if subj else "",
        "situation": _situation(due.get("case", ""), due.get("buoc", "")),
        "level": level,
    }


def build(child: str, due: dict, level: str, allow_generate: bool) -> str:
    """Trả câu nhắc cho (child, due, level). Sinh AI nếu cache trống & cho phép."""
    _reset_if_new_day()
    key = (child, due.get("session", ""), due.get("case", ""), level)
    if key in _cache:
        return _cache[key]
    fallback = due.get("message", "")
    if not allow_generate:
        return fallback
    text = claude_client.generate_reminder(_context(child, due, level))
    if text:
        _cache[key] = text
        return text
    return fallback  # AI lỗi → câu tĩnh, KHÔNG cache để lần sau thử lại
