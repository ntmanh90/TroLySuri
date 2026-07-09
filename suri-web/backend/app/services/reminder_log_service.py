"""Nhật ký nhắc — CHỈ ngày hiện tại (sang ngày mới tự xoá, không lưu quá khứ).

Ghi `data/reminder_log.json`. Dùng để: đếm số lần đã nhắc (giới hạn 3), đánh dấu đã báo bố,
và hiển thị "Nhật ký nhắc hôm nay" cho bố mẹ trên Dashboard.
"""
import json
from datetime import date, datetime
from pathlib import Path

from app.logger import get_logger
from app.services import session_service as ss

log = get_logger()

DATA_DIR = Path(__file__).parent.parent.parent / "data"
LOG_FILE = DATA_DIR / "reminder_log.json"


def child_label(child: str) -> str:
    return ss.get_learner().get("name", child)


CASE_LABEL = {
    "prepare": "Sắp đến giờ học",
    "not_started": "Chưa học",
    "overtime": "Quá giờ chưa xong",
    "acknowledged": "Bé đã xác nhận",
    "escalated": "Đã báo bố",
}


def _case_label(case: str) -> str:
    # Case cấp bước có dạng "step{idx}" → nhãn chung.
    if case.startswith("step"):
        return "Quá giờ ở bước"
    return CASE_LABEL.get(case, case)


def _today() -> str:
    return date.today().isoformat()


def _load() -> dict:
    today = _today()
    if not LOG_FILE.exists():
        return {"date": today, "counts": {}, "escalated": {}, "entries": []}
    try:
        with open(LOG_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        log.error(f"Error loading reminder_log.json: {e}")
        data = {}
    # Sang ngày mới → reset, không giữ quá khứ
    if data.get("date") != today:
        return {"date": today, "counts": {}, "escalated": {}, "entries": []}
    data.setdefault("counts", {})
    data.setdefault("escalated", {})
    data.setdefault("entries", [])
    return data


def _save(data: dict):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _key(child: str, session: str, case: str) -> str:
    return f"{child}:{session}:{case}"


def count(child: str, session: str, case: str) -> int:
    return _load()["counts"].get(_key(child, session, case), 0)


def _append_entry(data: dict, child: str, session: str, case: str, message: str, count_val: int | None):
    data["entries"].append({
        "time": datetime.now().strftime("%H:%M"),
        "child": child,
        "child_label": child_label(child),
        "session": session,
        "case": case,
        "case_label": _case_label(case),
        "count": count_val,
        "message": message,
    })


def record(child: str, session: str, case: str, message: str) -> int:
    """Ghi một lần đã nhắc, tăng bộ đếm. Trả về số lần đã nhắc của (child,session,case)."""
    data = _load()
    k = _key(child, session, case)
    new_count = data["counts"].get(k, 0) + 1
    data["counts"][k] = new_count
    _append_entry(data, child, session, case, message, new_count)
    _save(data)
    return new_count


def record_note(child: str, session: str, case: str, message: str):
    """Ghi một dòng nhật ký không tăng bộ đếm (vd: bé xác nhận, đã báo bố)."""
    data = _load()
    _append_entry(data, child, session, case, message, None)
    _save(data)


def is_escalated(child: str, session: str, case: str) -> bool:
    return bool(_load()["escalated"].get(_key(child, session, case)))


def mark_escalated(child: str, session: str, case: str):
    data = _load()
    data["escalated"][_key(child, session, case)] = True
    _save(data)


def get_today_entries() -> list[dict]:
    return _load()["entries"]
