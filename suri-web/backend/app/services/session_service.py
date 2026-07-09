import json
from datetime import datetime
from pathlib import Path

from app.logger import get_logger
from app.services import subjects_service as subs

log = get_logger()

DATA_DIR = Path(__file__).parent.parent.parent / "data"
SCHEDULE_FILE = DATA_DIR / "schedule.json"
LEARNER_FILE = DATA_DIR / "learner.json"

# Một người học duy nhất. Giữ khái niệm "child" trong code nhưng cố định 1 id để
# mọi vòng lặp/khoá dữ liệu cũ vẫn chạy với đúng 1 phần tử.
LEARNER_ID = "be"
CHILDREN = [LEARNER_ID]

_DAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

_DEFAULT_LEARNER = {"name": "bé", "full_name": "Bé", "avatar": "", "grade": 1}

_schedule: dict = {}
_learner: dict | None = None


# ── Hồ sơ người học ───────────────────────────────────────────────────────────

def get_learner() -> dict:
    global _learner
    if _learner is None:
        if LEARNER_FILE.exists():
            try:
                with open(LEARNER_FILE, encoding="utf-8") as f:
                    data = json.load(f)
                _learner = {**_DEFAULT_LEARNER, **data}
            except Exception as e:
                log.error(f"Error loading learner.json: {e}")
                _learner = dict(_DEFAULT_LEARNER)
        else:
            _learner = dict(_DEFAULT_LEARNER)
    return _learner


def save_learner(data: dict) -> dict:
    global _learner
    cur = get_learner()
    merged = {**cur, **{k: v for k, v in data.items() if v is not None}}
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(LEARNER_FILE, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    _learner = merged
    return merged


def get_child_config(child: str | None = None) -> dict:
    le = get_learner()
    return {"grade": le.get("grade", 1), "label": le.get("full_name", "Bé")}


# ── Thời khóa biểu v2 (danh sách buổi động: giờ bắt đầu + ngày trong tuần) ─────

def load_schedule() -> dict:
    global _schedule
    try:
        with open(SCHEDULE_FILE, encoding="utf-8") as f:
            data = json.load(f)
        # Tương thích: nếu là kiểu cũ (dict morning/afternoon/evening) → gói vào list
        if isinstance(data.get("sessions"), list):
            _schedule = data
        else:
            _schedule = {"sessions": _migrate_old(data)}
        log.info(f"Loaded schedule: {len(_schedule.get('sessions', []))} buổi")
    except Exception as e:
        log.error(f"Error loading schedule.json: {e}")
        _schedule = {"sessions": []}
    return _schedule


def _migrate_old(old: dict) -> list:
    """Đổi schedule kiểu cũ {morning,afternoon,evening} → danh sách buổi."""
    out = []
    starts = {"morning": "07:30", "afternoon": "14:00", "evening": "19:30"}
    ends = {"morning": "11:00", "afternoon": "17:30", "evening": "21:00"}
    for key in ("morning", "afternoon", "evening"):
        sess = old.get(key)
        if not isinstance(sess, dict):
            continue
        out.append({
            "id": key,
            "label": sess.get("label", key),
            "start_time": starts.get(key, "08:00"),
            "end_time": ends.get(key, ""),
            "days": None,
            "steps": sess.get("steps", []),
        })
    return out


def get_schedule() -> dict:
    if not _schedule:
        load_schedule()
    return _schedule


def save_schedule(data: dict) -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    sessions = data.get("sessions", []) if isinstance(data, dict) else []
    with open(SCHEDULE_FILE, "w", encoding="utf-8") as f:
        json.dump({"sessions": sessions}, f, ensure_ascii=False, indent=2)
    return load_schedule()


def _sessions() -> list[dict]:
    return get_schedule().get("sessions", [])


def all_session_ids() -> list[str]:
    return [s.get("id", "") for s in _sessions()]


def get_session_info(session_id: str) -> dict:
    return next((s for s in _sessions() if s.get("id") == session_id), {})


def get_session_label(session_id: str) -> str:
    return get_session_info(session_id).get("label", session_id)


def get_session_steps(session_id: str) -> list[dict]:
    return get_session_info(session_id).get("steps", [])


def get_session_start(session_id: str) -> str:
    return get_session_info(session_id).get("start_time", "")


def sessions_for_today(now: datetime | None = None) -> list[dict]:
    """Các buổi áp dụng cho thứ hôm nay, sắp theo giờ bắt đầu."""
    now = now or datetime.now()
    day_key = _DAY_KEYS[now.weekday()]
    out = []
    for s in _sessions():
        days = s.get("days")
        if days is None or day_key in days:
            out.append(s)
    return sorted(out, key=lambda s: s.get("start_time", "99:99"))


def _to_minutes(hhmm: str) -> int:
    try:
        h, m = hhmm.split(":")
        return int(h) * 60 + int(m)
    except Exception:
        return 0


def get_current_session(now: datetime | None = None) -> str:
    """Buổi hiện tại của hôm nay.

    Ưu tiên buổi mà bây giờ nằm trong khung [giờ bắt đầu, giờ kết thúc]. Nếu không
    buổi nào chứa thời điểm này → lấy buổi có giờ bắt đầu ≤ bây giờ muộn nhất (để bé
    còn làm nốt). Trước giờ buổi đầu → buổi đầu. Không có buổi nào → "".
    """
    now = now or datetime.now()
    todays = sessions_for_today(now)
    if not todays:
        return ""
    now_min = now.hour * 60 + now.minute

    for s in todays:
        st = _to_minutes(s.get("start_time", "99:99"))
        et = _to_minutes(s.get("end_time")) if s.get("end_time") else 24 * 60
        if st <= now_min <= et:
            return s.get("id", "")

    current = todays[0]
    for s in todays:
        if _to_minutes(s.get("start_time", "99:99")) <= now_min:
            current = s
    return current.get("id", "")


def get_session_subjects(session_id: str) -> list[str]:
    return [s["subject"] for s in get_session_steps(session_id)
            if s.get("type") == "lesson" and s.get("subject")]


def get_first_lesson_subject(session_id: str) -> str | None:
    subjects = get_session_subjects(session_id)
    return subjects[0] if subjects else None


def get_subject_label(subject: str) -> str:
    """Tên môn (động) từ subjects_service; fallback chính id nếu không thấy."""
    if not subject:
        return ""
    return subs.get_subject_name(subject)


# Giữ cho tương thích: luật "chỉ nhạc sau cutoff" đã bỏ ở mô hình mới.
def is_after_cutoff(session_id: str) -> bool:
    return False
