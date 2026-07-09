"""Đánh giá lời nhắc — cấu hình NẰM TRONG thời khóa biểu (schedule.json).

Mô hình 2 tầng:
- Cấp buổi ("vào học đúng giờ"): prepare / not_started, đọc từ `session.remind`
  (giờ/ngày lấy thẳng từ buổi: start_time + days).
- Cấp bước ("đừng cà kê"): bước hiện tại quá `remind_after_minutes` (tính theo
  step_started_at) → case `step{idx}`. Chỉ với bước bật `remind`.

`reminders.json` (kiểu cũ, keyed theo buổi) chỉ còn dùng để migrate một lần sang
schedule (giữ lại câu prepare/not_started bố mẹ đã nhập).
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

from app.logger import get_logger
from app.services import session_service as ss
from app.services import progress_service as ps

log = get_logger()

DATA_DIR = Path(__file__).parent.parent.parent / "data"
OLD_REMINDERS_FILE = DATA_DIR / "reminders.json"

_DAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

CASES = ["prepare", "not_started"]  # cấp buổi; cấp bước dùng case "step{idx}"

_DEFAULT_REMIND = {
    "enabled": True,
    "ai_dynamic": True,   # cho Suri tự diễn đạt lời nhắc (đa dạng, đổi giọng theo số lần)
    "prepare_before_minutes": 15,
    "repeat_every_minutes": 5,
    "snooze_minutes": 10,
    "max_reminders": 3,
    "scripts": {"prepare": "", "not_started": ""},
}

# Mặc định bật nhắc "quá giờ bước" cho các bước học; tắt cho giải trí/nghỉ.
_STEP_REMIND_DEFAULT = {
    "lesson": True, "exercise": True, "homework": True,
    "break": False, "entertainment": False, "music": False, "reading": False,
}


# ── Cấu hình lấy từ schedule ──────────────────────────────────────────────────

def _session_remind(session_id: str) -> dict:
    cfg = ss.get_session_info(session_id).get("remind") or {}
    return {**_DEFAULT_REMIND, **cfg}


def snooze_minutes(session_id: str) -> int:
    return int(_session_remind(session_id).get("snooze_minutes", 10) or 10)


def ai_enabled(session_id: str) -> bool:
    """Buổi này có cho Suri tự sinh câu nhắc động không (mặc định có)."""
    return bool(_session_remind(session_id).get("ai_dynamic", True))


# ── Migration một lần: nhồi khối remind vào schedule ──────────────────────────

def migrate_reminders_into_schedule():
    """Nếu buổi/bước trong schedule còn thiếu cấu hình nhắc → seed mặc định và
    copy câu cũ từ reminders.json (nếu có). Idempotent: chỉ điền chỗ thiếu."""
    schedule = ss.get_schedule()
    sessions = schedule.get("sessions", [])
    if not sessions:
        return

    old_sessions = {}
    if OLD_REMINDERS_FILE.exists():
        try:
            with open(OLD_REMINDERS_FILE, encoding="utf-8") as f:
                old_sessions = (json.load(f) or {}).get("sessions", {}) or {}
        except Exception as e:
            log.error(f"Error reading old reminders.json for migration: {e}")

    changed = False
    for s in sessions:
        if "remind" not in s:
            old = old_sessions.get(s.get("id", ""), {})
            remind = {**_DEFAULT_REMIND}
            for k in ("enabled", "prepare_before_minutes", "repeat_every_minutes",
                      "snooze_minutes", "max_reminders"):
                if k in old:
                    remind[k] = old[k]
            old_scripts = old.get("scripts") or {}
            remind["scripts"] = {
                "prepare": old_scripts.get("prepare", ""),
                "not_started": old_scripts.get("not_started", ""),
            }
            s["remind"] = remind
            changed = True
        for step in s.get("steps", []):
            if "remind" not in step:
                step["remind"] = _STEP_REMIND_DEFAULT.get(step.get("type"), False)
                changed = True
            if step.get("remind") and "remind_after_minutes" not in step and step.get("minutes"):
                step["remind_after_minutes"] = step["minutes"]
                changed = True

    if changed:
        ss.save_schedule(schedule)
        log.info("Reminder config migrated into schedule.json")


# ── Helpers dựng câu ──────────────────────────────────────────────────────────

def _child_first_name(child: str) -> str:
    return ss.get_learner().get("name", child)


def _fill(text: str, child: str, session: str | None, buoc: str = "") -> str:
    ten = _child_first_name(child)
    mon = ""
    if session:
        subj = ss.get_first_lesson_subject(session)
        mon = ss.get_subject_label(subj) if subj else ""
    return (text or "").replace("{ten}", ten).replace("{mon}", mon).replace("{buoc}", buoc)


def _with_name(child: str, text: str) -> str:
    """Luôn xưng tên bé ở đầu lời nhắc để biết ai đang được nhắc."""
    ten = _child_first_name(child)
    t = (text or "").strip()
    if t.lower().startswith(ten.lower()):
        return t
    return f"{ten} ơi, {t}"


def _step_label(step: dict) -> str:
    t = step.get("type")
    if t in ("lesson", "exercise"):
        return ss.get_subject_label(step.get("subject", "")) or "bài học"
    return step.get("label") or {
        "homework": "bài tập", "reading": "đọc sách",
        "entertainment": "giải trí", "music": "nghe nhạc", "break": "giờ nghỉ",
    }.get(t, "phần này")


def _enabled_today(now: datetime) -> str:
    return _DAY_KEYS[now.weekday()]


# ── Đánh giá ──────────────────────────────────────────────────────────────────

def _parse_iso(value: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(value) if value else None
    except Exception:
        return None


def _start_dt(session_id: str, now: datetime) -> datetime | None:
    start = ss.get_session_start(session_id)
    try:
        h, m = start.split(":")
        return now.replace(hour=int(h), minute=int(m), second=0, microsecond=0)
    except Exception:
        return None


def _cadence(cfg: dict) -> dict:
    return {
        "repeat_every_minutes": int(cfg.get("repeat_every_minutes", 5) or 5),
        "snooze_minutes": int(cfg.get("snooze_minutes", 10) or 10),
        "max_reminders": int(cfg.get("max_reminders", 3) or 3),
    }


def evaluate(child: str, now: datetime | None = None) -> dict | None:
    """Tình huống nhắc đang đến hạn cho bé (hoặc None).

    {session, case, message, repeat_every_minutes, snooze_minutes, max_reminders, step_index?}
    """
    now = now or datetime.now()
    current = ss.get_current_session(now)

    for s in ss.sessions_for_today(now):
        session = s.get("id", "")
        cfg = _session_remind(session)
        if not cfg.get("enabled", True):
            continue
        start = _start_dt(session, now)
        if not start:
            continue

        started = ps.is_session_started(child, session)

        # ── Cấp buổi: chưa bắt đầu ──
        if not started:
            prepare_before = int(cfg.get("prepare_before_minutes", 0) or 0)
            prepare_at = start - timedelta(minutes=prepare_before)
            scripts = cfg.get("scripts") or {}
            if start <= now and session == current:
                return {
                    "session": session, "case": "not_started", "buoc": "",
                    "message": _with_name(child, _fill(scripts.get("not_started", ""), child, session)),
                    **_cadence(cfg),
                }
            if prepare_at <= now < start:
                return {
                    "session": session, "case": "prepare", "buoc": "",
                    "message": _with_name(child, _fill(scripts.get("prepare", ""), child, session)),
                    **_cadence(cfg),
                }
            continue

        # ── Cấp bước: đang ở một bước quá lâu ──
        if session != current:
            continue
        state = ps.get_step_state(child, session)
        idx = state.get("step_index", 0)
        steps = ss.get_session_steps(session)
        if idx >= len(steps):
            continue
        step = steps[idx]
        if not step.get("remind"):
            continue
        after = step.get("remind_after_minutes", step.get("minutes"))
        if not after:
            continue
        started_at = _parse_iso(state.get("step_started_at"))
        if not started_at or now - started_at <= timedelta(minutes=int(after)):
            continue

        buoc = _step_label(step)
        script = step.get("remind_script") or "con đang làm {buoc} hơi lâu rồi, cố lên nhé!"
        return {
            "session": session, "case": f"step{idx}", "step_index": idx, "buoc": buoc,
            "message": _with_name(child, _fill(script, child, session, buoc)),
            **_cadence(cfg),
        }

    return None
