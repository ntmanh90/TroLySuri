import json
from datetime import date, datetime
from pathlib import Path

from app.logger import get_logger
from app.services import session_service as ss
from app.services import subjects_service as subs

log = get_logger()

DATA_DIR = Path(__file__).parent.parent.parent / "data"
PROGRESS_FILE = DATA_DIR / "progress.json"

# 1 người học; môn & buổi nay đều ĐỘNG (lấy từ subjects_service / session_service).
CHILDREN = ss.CHILDREN


def _subjects() -> list[str]:
    return subs.subject_ids()


def _sessions() -> list[str]:
    return ss.all_session_ids()


def _default_topics() -> dict:
    return {
        child: {subj: {"planned": 0, "completed": -1} for subj in _subjects()}
        for child in CHILDREN
    }


def _default() -> dict:
    return {"sessions": {}, "topics": _default_topics(), "history": []}


def _load() -> dict:
    if not PROGRESS_FILE.exists():
        return _default()
    try:
        with open(PROGRESS_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        log.error(f"Error loading progress: {e}")
        return _default()
    _normalize_topics(data)
    return data


def _normalize_topics(data: dict):
    """Seed cấu trúc {planned, completed} cho người học, mọi môn hiện có (giữ entry cũ)."""
    topics = data.setdefault("topics", {})
    for child in CHILDREN:
        child_topics = topics.setdefault(child, {})
        for subj in _subjects():
            cur = child_topics.get(subj)
            if isinstance(cur, dict):
                child_topics[subj] = {
                    "planned": int(cur.get("planned", 0)),
                    "completed": int(cur.get("completed", -1)),
                }
            else:
                child_topics[subj] = {"planned": 0, "completed": -1}


def _save(data: dict):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _today() -> str:
    return date.today().isoformat()


def _empty_child_session() -> dict:
    return {
        "step_index": 0,
        "started_at": None,            # mốc bé bấm Bắt đầu phiên (cho stop nhắc)
        "homework_confirmed": False,
        "step_started_at": None,       # mốc bắt đầu bước hiện tại (cho đếm giờ, chống reset khi reload)
    }


def _ensure_today(data: dict):
    today = _today()
    day = data.setdefault("sessions", {}).setdefault(today, {})
    for session in _sessions():
        s = day.setdefault(session, {})
        for child in CHILDREN:
            s.setdefault(child, _empty_child_session())


# ── Topic / lesson plan ──────────────────────────────────────────────────────

def _topic_entry(data: dict, child: str, subject: str) -> dict:
    return data["topics"].setdefault(child, {}).setdefault(
        subject, {"planned": 0, "completed": -1}
    )


def get_planned_index(child: str, subject: str) -> int:
    data = _load()
    return _topic_entry(data, child, subject).get("planned", 0)


def get_completed_index(child: str, subject: str) -> int:
    data = _load()
    return _topic_entry(data, child, subject).get("completed", -1)


def get_topic_plan(child: str, subject: str) -> dict:
    data = _load()
    return dict(_topic_entry(data, child, subject))


def set_planned_index(child: str, subject: str, index: int):
    data = _load()
    entry = _topic_entry(data, child, subject)
    entry["planned"] = max(0, int(index))
    _save(data)


def mark_lesson_completed(child: str, subject: str):
    """Xem hết video bài 'planned' → completed = planned, planned = completed + 1."""
    data = _load()
    entry = _topic_entry(data, child, subject)
    entry["completed"] = entry.get("planned", 0)
    entry["planned"] = entry["completed"] + 1
    _save(data)


# ── Step state (per-bé, theo bước) ───────────────────────────────────────────

def _child_session(data: dict, session: str, child: str) -> dict:
    day = data.setdefault("sessions", {}).setdefault(_today(), {})
    return day.setdefault(session, {}).setdefault(child, _empty_child_session())


def get_step_state(child: str, session: str) -> dict:
    data = _load()
    _ensure_today(data)
    s = _child_session(data, session, child)
    _save(data)
    return s


def mark_session_started(child: str, session: str):
    data = _load()
    _ensure_today(data)
    s = _child_session(data, session, child)
    if not s.get("started_at"):
        s["started_at"] = datetime.now().isoformat()
    _save(data)


def is_session_started(child: str, session: str) -> bool:
    data = _load()
    _ensure_today(data)
    return bool(_child_session(data, session, child).get("started_at"))


def advance_step(child: str, session: str):
    data = _load()
    _ensure_today(data)
    s = _child_session(data, session, child)
    s["step_index"] = s.get("step_index", 0) + 1
    s["step_started_at"] = None  # bước mới sẽ tự tính mốc giờ ở lần GET đầu
    _save(data)


def ensure_step_started(child: str, session: str) -> str:
    """Đặt mốc bắt đầu bước hiện tại nếu chưa có; trả về mốc (ISO)."""
    data = _load()
    _ensure_today(data)
    s = _child_session(data, session, child)
    if not s.get("step_started_at"):
        s["step_started_at"] = datetime.now().isoformat()
        _save(data)
    return s["step_started_at"]


def set_homework_confirmed(child: str, session: str):
    data = _load()
    _ensure_today(data)
    _child_session(data, session, child)["homework_confirmed"] = True
    _save(data)


def _entertainment_step_index(session: str) -> int | None:
    for i, step in enumerate(ss.get_session_steps(session)):
        if step.get("type") == "entertainment":
            return i
    return None


def is_entertainment_unlocked(child: str, session: str) -> bool:
    """Mở khi bé đã đi qua hết các bước học và tới (hoặc vượt) bước giải trí."""
    ent_idx = _entertainment_step_index(session)
    if ent_idx is None:
        return False
    state = get_step_state(child, session)
    return state.get("step_index", 0) >= ent_idx


# ── History ──────────────────────────────────────────────────────────────────

def add_history(entry: dict):
    data = _load()
    entry["timestamp"] = datetime.now().isoformat()
    data.setdefault("history", []).append(entry)
    _save(data)


def get_day_sessions(day: str) -> dict:
    """Trạng thái các buổi của MỘT ngày (giữ theo ngày, không bị reset). {} nếu chưa có."""
    return _load().get("sessions", {}).get(day, {})


def get_history(child: str | None = None) -> list[dict]:
    """Lịch sử xem video (mọi ngày). Lọc theo bé nếu truyền `child`."""
    history = _load().get("history", [])
    if child is None:
        return history
    return [h for h in history if h.get("child") == child]


def get_progress_summary(child: str) -> dict:
    data = _load()
    topics = data["topics"].get(child, {})
    history = [h for h in data.get("history", []) if h.get("child") == child]
    return {
        "child": child,
        "topics": topics,
        "total_watched": len(history),
    }
