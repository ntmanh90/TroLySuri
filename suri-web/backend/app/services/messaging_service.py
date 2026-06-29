"""Module nhắn tin (STUB).

Khi bé bị nhắc quá số lần cho phép mà vẫn chưa thực hiện, hệ thống "báo bố".
Module nhắn tin thật (giữa bố và Khoa/Khôi) sẽ làm ở bước sau — hiện chỉ ghi log +
một dòng nhật ký "đã báo bố" để bố mẹ thấy trên Dashboard.
"""
from app.logger import get_logger
from app.services import reminder_log_service as rl

log = get_logger()

_CASE_DESC = {
    "not_started": "chưa bắt đầu học",
    "overtime": "chưa học xong",
}


def notify_dad(child: str, session: str, case: str, message: str):
    """STUB: báo cho bố. Chưa gửi tin thật, chỉ log + ghi nhật ký."""
    ten = rl.CHILD_LABEL.get(child, child)
    desc = _CASE_DESC.get(case, case)
    note = f"Đã báo bố: {ten} {desc} (đã nhắc đủ số lần)."
    log.info(f"   -> [messaging stub] {note}")
    rl.record_note(child, session, "escalated", note)
