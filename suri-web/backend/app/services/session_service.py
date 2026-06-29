import json
from datetime import datetime
from pathlib import Path

from app.logger import get_logger

log = get_logger()

DATA_DIR = Path(__file__).parent.parent.parent / "data"
SCHEDULE_FILE = DATA_DIR / "schedule.json"

# Nhãn môn có dấu, dùng cho giọng nói ({mon}) và hiển thị
SUBJECT_LABELS = {
    "toan":       "Toán",
    "tieng_viet": "Tiếng Việt",
    "tieng_anh":  "Tiếng Anh",
    "ky_nang":    "Kỹ năng",
}

# Cấu hình từng bé (đã bỏ tham số quiz)
CHILD_CONFIG = {
    "khoi": {"grade": 1, "label": "Tuấn Khôi"},
    "khoa": {"grade": 2, "label": "Tuấn Khoa"},
}

CHILDREN = ["khoi", "khoa"]

_schedule: dict = {}


def load_schedule() -> dict:
    """Nạp schedule.json vào bộ nhớ (gọi lúc khởi động)."""
    global _schedule
    try:
        with open(SCHEDULE_FILE, encoding="utf-8") as f:
            _schedule = json.load(f)
        log.info(f"Loaded schedule: {list(_schedule.keys())}")
    except Exception as e:
        log.error(f"Error loading schedule.json: {e}")
        _schedule = {}
    return _schedule


def get_schedule() -> dict:
    if not _schedule:
        load_schedule()
    return _schedule


def save_schedule(data: dict) -> dict:
    """Ghi schedule.json rồi nạp lại vào bộ nhớ để các bước có hiệu lực ngay."""
    DATA_DIR = SCHEDULE_FILE.parent
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(SCHEDULE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return load_schedule()


def get_current_session() -> str:
    """Map giờ đồng hồ → phiên theo cutoff trong schedule."""
    hour = datetime.now().hour
    sched = get_schedule()
    morning_cut = sched.get("morning", {}).get("cutoff", 11)
    afternoon_cut = sched.get("afternoon", {}).get("cutoff", 18)
    if hour < morning_cut:
        return "morning"
    if hour < afternoon_cut:
        return "afternoon"
    return "evening"


def is_after_cutoff(session: str) -> bool:
    hour = datetime.now().hour
    cutoff = get_schedule().get(session, {}).get("cutoff", 22)
    return hour >= cutoff


def get_session_info(session: str) -> dict:
    return get_schedule().get(session, {})


def get_session_label(session: str) -> str:
    return get_schedule().get(session, {}).get("label", session)


def get_session_steps(session: str) -> list[dict]:
    return get_schedule().get(session, {}).get("steps", [])


def get_session_subjects(session: str) -> list[str]:
    """Các môn (lesson) trong phiên, theo thứ tự."""
    return [s["subject"] for s in get_session_steps(session) if s.get("type") == "lesson"]


def get_first_lesson_subject(session: str) -> str | None:
    """Môn của video học đầu tiên trong phiên (dùng cho {mon} khi nhắc/chào)."""
    subjects = get_session_subjects(session)
    return subjects[0] if subjects else None


def get_subject_label(subject: str) -> str:
    return SUBJECT_LABELS.get(subject, subject)


def get_child_config(child: str) -> dict:
    return CHILD_CONFIG.get(child, CHILD_CONFIG["khoi"])
