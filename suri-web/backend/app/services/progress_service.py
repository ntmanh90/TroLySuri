import json
import os
from datetime import date, datetime
from pathlib import Path
from app.logger import get_logger

log = get_logger()

DATA_DIR = Path(__file__).parent.parent.parent / "data"
PROGRESS_FILE = DATA_DIR / "progress.json"

_DEFAULT = {
    "sessions": {},
    "topics": {
        "khoi": {"toan": 0, "tieng_viet": 0, "tieng_anh": 0},
        "khoa": {"toan": 0, "tieng_viet": 0, "tieng_anh": 0},
        "chung": {"ky_nang": 0},
    },
    "history": [],
}


def _load() -> dict:
    if not PROGRESS_FILE.exists():
        return _DEFAULT.copy()
    try:
        with open(PROGRESS_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        log.error(f"Error loading progress: {e}")
        return _DEFAULT.copy()


def _save(data: dict):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _today() -> str:
    return date.today().isoformat()


def _ensure_today(data: dict):
    today = _today()
    if today not in data["sessions"]:
        data["sessions"][today] = {
            "morning": {
                "math_done": {"khoi": False, "khoa": False},
                "math_scores": {"khoi": 0, "khoa": 0},
                "comm_done": False,
                "entertainment_minutes": None,
                "entertainment_started_at": None,
            },
            "afternoon": {
                "viet_done": {"khoi": False, "khoa": False},
            },
            "evening": {
                "english_done": {"khoi": False, "khoa": False},
            },
        }


# --- Topic index ---

def get_topic_index(child: str, subject: str) -> int:
    data = _load()
    if child == "chung":
        return data["topics"]["chung"].get(subject, 0)
    return data["topics"].get(child, {}).get(subject, 0)


def advance_topic(child: str, subject: str):
    data = _load()
    if child == "chung":
        data["topics"]["chung"][subject] = data["topics"]["chung"].get(subject, 0) + 1
    else:
        data["topics"][child][subject] = data["topics"].get(child, {}).get(subject, 0) + 1
    _save(data)


# --- Session status ---

def get_session_status(session: str) -> dict:
    data = _load()
    _ensure_today(data)
    return data["sessions"][_today()][session]


def mark_subject_done(session: str, subject_key: str, child: str, score: int = 0):
    data = _load()
    _ensure_today(data)
    today = data["sessions"][_today()]
    s = today[session]

    if subject_key == "math_done":
        s.setdefault("math_done", {"khoi": False, "khoa": False})[child] = True
        s.setdefault("math_scores", {"khoi": 0, "khoa": 0})[child] = score
    elif subject_key == "viet_done":
        s.setdefault("viet_done", {"khoi": False, "khoa": False})[child] = True
    elif subject_key == "english_done":
        s.setdefault("english_done", {"khoi": False, "khoa": False})[child] = True
    elif subject_key == "comm_done":
        s["comm_done"] = True

    _save(data)


def set_entertainment_start(session: str, minutes: int):
    data = _load()
    _ensure_today(data)
    s = data["sessions"][_today()][session]
    s["entertainment_minutes"] = minutes
    s["entertainment_started_at"] = datetime.now().isoformat()
    _save(data)


def is_entertainment_unlocked(session: str) -> tuple[bool, int]:
    """Returns (unlocked, minutes)"""
    data = _load()
    _ensure_today(data)
    s = data["sessions"][_today()][session]

    if session == "morning":
        math = s.get("math_done", {})
        comm = s.get("comm_done", False)
        if math.get("khoi") and math.get("khoa") and comm:
            minutes = s.get("entertainment_minutes") or _calc_morning_minutes(s)
            return True, minutes
    elif session == "afternoon":
        viet = s.get("viet_done", {})
        if viet.get("khoi") and viet.get("khoa"):
            return True, 0  # no timer for afternoon
    elif session == "evening":
        eng = s.get("english_done", {})
        if eng.get("khoi") and eng.get("khoa"):
            return True, 0

    return False, 0


def _calc_morning_minutes(s: dict) -> int:
    scores = s.get("math_scores", {})
    total = scores.get("khoi", 0) + scores.get("khoa", 0)
    return max(10, min(15, total))


# --- History ---

def add_history(entry: dict):
    data = _load()
    entry["timestamp"] = datetime.now().isoformat()
    data["history"].append(entry)
    _save(data)


def get_progress_summary(child: str) -> dict:
    data = _load()
    topics = data["topics"].get(child, {})
    history = [h for h in data["history"] if h.get("child") == child]
    return {
        "child": child,
        "topic_indices": topics,
        "total_sessions": len(history),
        "sessions_passed": sum(1 for h in history if h.get("session_completed")),
        "topics_passed": sum(1 for h in history if h.get("topic_passed")),
    }
