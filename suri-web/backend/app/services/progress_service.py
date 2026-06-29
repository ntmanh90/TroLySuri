import json
from datetime import date, datetime
from pathlib import Path

from app.logger import get_logger
from app.services import session_service as ss

log = get_logger()

DATA_DIR = Path(__file__).parent.parent.parent / "data"
PROGRESS_FILE = DATA_DIR / "progress.json"

CHILDREN = ["khoi", "khoa"]
SUBJECTS = ["toan", "tieng_viet", "tieng_anh", "ky_nang"]
SESSIONS = ["morning", "afternoon", "evening"]


def _default_topics() -> dict:
    return {
        child: {subj: {"planned": 0, "completed": -1} for subj in SUBJECTS}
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
    """Đảm bảo topics đúng cấu trúc {planned, completed} cho khoi/khoa, mọi môn."""
    topics = data.setdefault("topics", {})
    topics.pop("chung", None)  # ky_nang giờ tách per-bé
    for child in CHILDREN:
        child_topics = topics.setdefault(child, {})
        for subj in SUBJECTS:
            cur = child_topics.get(subj)
            if isinstance(cur, dict):
                child_topics[subj] = {
                    "planned": int(cur.get("planned", 0)),
                    "completed": int(cur.get("completed", -1)),
                }
            elif isinstance(cur, int):
                # Migrate kiểu cũ: int là con trỏ "bài kế tiếp"
                child_topics[subj] = {"planned": cur, "completed": cur - 1}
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
    for session in SESSIONS:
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

def get_step_state(child: str, session: str) -> dict:
    data = _load()
    _ensure_today(data)
    _save(data)
    return data["sessions"][_today()][session][child]


def mark_session_started(child: str, session: str):
    data = _load()
    _ensure_today(data)
    s = data["sessions"][_today()][session][child]
    if not s.get("started_at"):
        s["started_at"] = datetime.now().isoformat()
    _save(data)


def is_session_started(child: str, session: str) -> bool:
    data = _load()
    _ensure_today(data)
    return bool(data["sessions"][_today()][session][child].get("started_at"))


def advance_step(child: str, session: str):
    data = _load()
    _ensure_today(data)
    s = data["sessions"][_today()][session][child]
    s["step_index"] = s.get("step_index", 0) + 1
    s["step_started_at"] = None  # bước mới sẽ tự tính mốc giờ ở lần GET đầu
    _save(data)


def ensure_step_started(child: str, session: str) -> str:
    """Đặt mốc bắt đầu bước hiện tại nếu chưa có; trả về mốc (ISO)."""
    data = _load()
    _ensure_today(data)
    s = data["sessions"][_today()][session][child]
    if not s.get("step_started_at"):
        s["step_started_at"] = datetime.now().isoformat()
        _save(data)
    return s["step_started_at"]


def set_homework_confirmed(child: str, session: str):
    data = _load()
    _ensure_today(data)
    data["sessions"][_today()][session][child]["homework_confirmed"] = True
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


def get_progress_summary(child: str) -> dict:
    data = _load()
    topics = data["topics"].get(child, {})
    history = [h for h in data.get("history", []) if h.get("child") == child]
    return {
        "child": child,
        "topics": topics,
        "total_watched": len(history),
    }
