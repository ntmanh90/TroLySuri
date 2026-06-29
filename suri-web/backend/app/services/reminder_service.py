import json
from datetime import datetime, timedelta
from pathlib import Path

from app.logger import get_logger
from app.services import session_service as ss
from app.services import progress_service as ps

log = get_logger()

DATA_DIR = Path(__file__).parent.parent.parent / "data"
REMINDERS_FILE = DATA_DIR / "reminders.json"

_DAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

# Các loại tình huống nhắc
CASES = ["prepare", "not_started", "overtime"]

_DEFAULT_SESSION = {
    "enabled": True,
    "audience": "both",
    "days": None,
    "study_at": "08:30",
    "duration_minutes": 90,
    "prepare_before_minutes": 15,
    "repeat_every_minutes": 5,
    "snooze_minutes": 10,
    "max_reminders": 3,
    "scripts": {"prepare": "", "not_started": "", "overtime": ""},
}


def get_config() -> dict:
    """Cấu hình nhắc theo buổi: {sessions: {morning/afternoon/evening: {...}}}."""
    if not REMINDERS_FILE.exists():
        return {"sessions": {}}
    try:
        with open(REMINDERS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        if "sessions" not in data:
            data = {"sessions": {}}
        return data
    except Exception as e:
        log.error(f"Error loading reminders.json: {e}")
        return {"sessions": {}}


def save_config(config: dict):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    sessions = config.get("sessions", config) if isinstance(config, dict) else {}
    with open(REMINDERS_FILE, "w", encoding="utf-8") as f:
        json.dump({"sessions": sessions}, f, ensure_ascii=False, indent=2)


def _parse_hhmm(value: str, now: datetime) -> datetime | None:
    try:
        h, m = value.split(":")
        return now.replace(hour=int(h), minute=int(m), second=0, microsecond=0)
    except Exception:
        return None


def _child_first_name(child: str) -> str:
    label = ss.get_child_config(child).get("label", child)
    return label.split()[-1] if label else child


def _fill(text: str, child: str, session: str | None) -> str:
    ten = _child_first_name(child)
    mon = ""
    if session:
        subj = ss.get_first_lesson_subject(session)
        mon = ss.get_subject_label(subj) if subj else ""
    return (text or "").replace("{ten}", ten).replace("{mon}", mon)


def _with_name(child: str, text: str) -> str:
    """Luôn xưng tên bé ở đầu lời nhắc để biết ai đang được nhắc."""
    ten = _child_first_name(child)
    t = (text or "").strip()
    if t.lower().startswith(ten.lower()):  # tránh lặp "Khoa ơi, Khoa ..."
        return t
    return f"{ten} ơi, {t}"


def _session_enabled_for(cfg: dict, child: str, now: datetime) -> bool:
    if not cfg.get("enabled", True):
        return False
    audience = cfg.get("audience", "both")
    if audience not in ("both", child):
        return False
    days = cfg.get("days")
    # days=None (thiếu trường) → mọi ngày; list → chỉ ngày được tích
    if days is not None and _DAY_KEYS[now.weekday()] not in days:
        return False
    return True


def _due_case(session: str, cfg: dict, child: str, now: datetime) -> str | None:
    """Tình huống nhắc đang đến hạn cho buổi này (ưu tiên overtime > not_started > prepare)."""
    study_at = _parse_hhmm(cfg.get("study_at", ""), now)
    if not study_at:
        return None
    duration = int(cfg.get("duration_minutes", 0) or 0)
    prepare_before = int(cfg.get("prepare_before_minutes", 0) or 0)
    deadline = study_at + timedelta(minutes=duration)
    prepare_at = study_at - timedelta(minutes=prepare_before)

    started = ps.is_session_started(child, session)
    completed = ps.is_entertainment_unlocked(child, session)

    cutoff = ss.get_session_info(session).get("cutoff")
    after_cutoff = cutoff is not None and now.hour >= cutoff

    # overtime: quá deadline, chưa hoàn thành, chưa qua cutoff
    if now >= deadline and not completed and not after_cutoff:
        return "overtime"
    # not_started: trong khoảng học, chưa bắt đầu
    if study_at <= now < deadline and not started:
        return "not_started"
    # prepare: trước giờ học, chưa bắt đầu
    if prepare_at <= now < study_at and not started:
        return "prepare"
    return None


def evaluate(child: str, now: datetime | None = None) -> dict | None:
    """Trả tình huống nhắc đang đến hạn cho bé (hoặc None).

    {session, case, message, repeat_every_minutes, snooze_minutes, max_reminders}
    """
    now = now or datetime.now()
    sessions = get_config().get("sessions", {})
    for session in ["morning", "afternoon", "evening"]:
        cfg = sessions.get(session)
        if not cfg or not _session_enabled_for(cfg, child, now):
            continue
        case = _due_case(session, cfg, child, now)
        if not case:
            continue
        script = (cfg.get("scripts") or {}).get(case, "")
        return {
            "session": session,
            "case": case,
            "message": _with_name(child, _fill(script, child, session)),
            "repeat_every_minutes": int(cfg.get("repeat_every_minutes", 5) or 5),
            "snooze_minutes": int(cfg.get("snooze_minutes", 10) or 10),
            "max_reminders": int(cfg.get("max_reminders", 3) or 3),
        }
    return None
