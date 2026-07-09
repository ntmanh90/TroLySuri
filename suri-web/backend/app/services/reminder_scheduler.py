"""Watchdog nền: đánh giá tình huống nhắc, ghi nhật ký + leo thang báo bố.

Lời nhắc hiển thị NGAY trên trang của bé (/khoi, /khoa): trang poll `active_for`
để lấy lời nhắc đang đến hạn rồi tự reng chuông + đọc + hiện nút "Tắt lời nhắc".

Mô hình mới: 3 tình huống (prepare / not_started / overtime), mỗi loại nhắc tối đa
`max_reminders` lần; bé bấm xác nhận → tạm hoãn `snooze_minutes`; hết số lần mà vẫn chưa
làm (not_started/overtime) → báo bố qua messaging_service (stub).
"""
import asyncio
from datetime import date, datetime, timedelta

from app.logger import get_logger
from app.services import session_service as ss
from app.services import reminder_service as rs
from app.services import reminder_log_service as rl
from app.services import messaging_service
from app.services import system_log_service as slog
from app.services import reminder_phrase
from app.services import email_service

log = get_logger()

POLL_SECONDS = 30
HEARTBEAT_EVERY_TICKS = 20  # ~10 phút (20 × 30s): nhịp tim cho biết tác vụ nền còn sống


def _should_escalate(case: str) -> bool:
    """Báo bố khi: tới giờ chưa học, hoặc cà kê quá lâu ở một bước."""
    return case == "not_started" or case.startswith("step")

# (child, session, case) -> mốc thời gian
_last_fired: dict[tuple[str, str, str], datetime] = {}
_snooze_until: dict[tuple[str, str, str], datetime] = {}
_state_date: date | None = None
_report_sent_date: date | None = None  # ngày đã gửi báo cáo học tập (tránh gửi trùng)


def _reset_if_new_day(today: date):
    global _state_date, _last_fired, _snooze_until
    if _state_date != today:
        _state_date = today
        _last_fired = {}
        _snooze_until = {}


def acknowledge(child: str, session: str, case: str):
    """Bé bấm xác nhận → tạm hoãn lần nhắc kế tiếp của tình huống này."""
    snooze = rs.snooze_minutes(session)
    now = datetime.now()
    _snooze_until[(child, session, case)] = now + timedelta(minutes=snooze)
    rl.record_note(child, session, "acknowledged",
                   f"{rl.child_label(child)} đã xác nhận, hoãn {snooze} phút.")
    log.info(f"   -> Ack: {child}/{session}/{case}, hoan {snooze} phut.")


def active_for(child: str, now: datetime | None = None):
    """Lời nhắc đang cần HIỂN THỊ ngay trên trang của bé (/khoi, /khoa).

    Tôn trọng số lần tối đa + thời gian hoãn (snooze) giống watchdog, nhưng KHÔNG
    ghi log / leo thang (việc đó do tick() lo). Trả None nếu không có gì để hiện.
    """
    now = now or datetime.now()
    _reset_if_new_day(now.date())
    due = rs.evaluate(child, now)
    if not due:
        return None
    session, case = due["session"], due["case"]
    cnt = rl.count(child, session, case)
    if cnt >= due["max_reminders"]:
        return None  # hết số lần nhắc → đã/đang leo thang báo bố, thôi hiện
    snooze_until = _snooze_until.get((child, session, case))
    if snooze_until is not None and snooze_until > now:
        return None  # bé vừa bấm "Tắt lời nhắc" → đang trong thời gian hoãn
    # Câu động + leo thang giọng (chỉ đọc cache, KHÔNG gọi AI ở đây để trang bé luôn nhanh)
    if rs.ai_enabled(session):
        level = reminder_phrase.tone_for(cnt, due["max_reminders"])
        due["level"] = level
        due["message"] = reminder_phrase.build(child, due, level, allow_generate=False)
    return due


async def tick():
    now = datetime.now()
    _reset_if_new_day(now.date())

    for child in ss.CHILDREN:
        due = rs.evaluate(child, now)
        if not due:
            continue
        session, case = due["session"], due["case"]
        key = (child, session, case)
        cnt = rl.count(child, session, case)
        max_n = due["max_reminders"]

        if cnt >= max_n:
            # Hết số lần nhắc: leo thang báo bố (chỉ not_started/overtime), một lần
            if _should_escalate(case) and not rl.is_escalated(child, session, case):
                messaging_service.notify_dad(child, session, case, due["message"])
                rl.mark_escalated(child, session, case)
            continue

        # Đủ điều kiện nhắc: qua khoảng lặp VÀ qua thời gian hoãn (nếu có)
        last = _last_fired.get(key)
        repeat = timedelta(minutes=due["repeat_every_minutes"])
        snooze_until = _snooze_until.get(key)
        ready_at = now
        if last is not None:
            ready_at = last + repeat
        if snooze_until is not None and snooze_until > ready_at:
            ready_at = snooze_until
        if now < ready_at:
            continue

        # Sinh câu động (AI) ở nền — chạy trong thread để KHÔNG chặn event loop.
        if rs.ai_enabled(session):
            level = reminder_phrase.tone_for(cnt, max_n)
            due["message"] = await asyncio.to_thread(
                reminder_phrase.build, child, due, level, True
            )

        # Ghi nhật ký mỗi lần đến hạn (trang của bé tự hiện lời nhắc qua active_for).
        rl.record(child, session, case, due["message"])
        _last_fired[key] = now


async def _maybe_send_daily_report(now: datetime):
    """Cuối ngày (>= SURI_REPORT_HOUR) gửi báo cáo học tập cho CHÍNH ngày hôm nay,
    mỗi ngày đúng một lần. Gửi trong thread để không chặn event loop (smtplib chặn)."""
    global _report_sent_date
    if not email_service.is_configured():
        return
    today = now.date()
    if _report_sent_date == today:
        return
    if now.hour < email_service.report_hour():
        return
    _report_sent_date = today  # đặt trước để lỗi cũng không gửi lại dồn dập trong ngày
    try:
        await asyncio.to_thread(email_service.send_daily_report, today.isoformat())
    except Exception as e:
        log.error(f"Gui bao cao hoc tap loi: {e}")
        slog.error("email", f"Gửi báo cáo học tập lỗi: {e}")


async def run_loop():
    log.info("Reminder watchdog: bat dau (poll moi %ds)." % POLL_SECONDS)
    slog.info("heartbeat", "Hệ thống đang chạy bình thường (watchdog nhắc hoạt động)")
    ticks = 0
    while True:
        try:
            await tick()
            await _maybe_send_daily_report(datetime.now())
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log.error(f"Reminder watchdog loi tick: {e}")
        ticks += 1
        if ticks % HEARTBEAT_EVERY_TICKS == 0:
            slog.info("heartbeat", "Hệ thống đang chạy bình thường (watchdog nhắc hoạt động)")
        await asyncio.sleep(POLL_SECONDS)


def on_remind_done():
    """Giữ lại để tương thích endpoint cũ; lời nhắc nay hiển thị ngay trên trang bé."""
    return None
