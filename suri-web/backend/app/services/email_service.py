"""Gửi email báo cáo học tập qua Gmail SMTP (KHÔNG cần mail server riêng).

Gmail đóng vai trò mail server trung gian: ta chỉ mở kết nối SMTP có mã hoá tới
`smtp.gmail.com:465` và đăng nhập bằng **App Password** (mật khẩu ứng dụng 16 ký tự,
tạo tại https://myaccount.google.com/apppasswords sau khi bật xác minh 2 bước).
KHÔNG dùng mật khẩu Gmail thật, KHÔNG cài thư viện ngoài (chỉ `smtplib` chuẩn).

Cấu hình qua biến môi trường (không để lộ trong code / git):
- `SURI_GMAIL_USER`         — địa chỉ Gmail dùng để gửi (vd: ban@gmail.com)
- `SURI_GMAIL_APP_PASSWORD` — App Password 16 ký tự (có thể có/không dấu cách)
- `SURI_REPORT_TO`          — nơi nhận (mặc định = SURI_GMAIL_USER, tức tự gửi cho mình)
- `SURI_REPORT_HOUR`        — giờ (0–23) tự gửi báo cáo cuối ngày (mặc định 20)

Vì nhật ký nhắc / hệ thống chỉ giữ NGÀY HIỆN TẠI (sang ngày mới tự xoá), báo cáo tự
động chạy vào cuối ngày cho CHÍNH ngày đó để còn đủ dữ liệu nhật ký. Kết quả học tập
lấy từ progress.json (lưu theo ngày) nên vẫn tra được cho ngày quá khứ.
"""
import os
import smtplib
import ssl
from datetime import date, datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape

from app.logger import get_logger
from app.services import session_service as ss
from app.services import subjects_service as subs
from app.services import progress_service as ps
from app.services import reminder_log_service as rl
from app.services import system_log_service as slog

log = get_logger()

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465  # SSL


def _user() -> str:
    return (os.getenv("SURI_GMAIL_USER") or "").strip()


def _password() -> str:
    # App Password thường hiển thị dạng "abcd efgh ijkl mnop"; bỏ dấu cách cho chắc.
    return (os.getenv("SURI_GMAIL_APP_PASSWORD") or "").replace(" ", "")


def _recipient() -> str:
    return (os.getenv("SURI_REPORT_TO") or _user()).strip()


def report_hour() -> int:
    try:
        h = int(os.getenv("SURI_REPORT_HOUR", "20"))
    except ValueError:
        h = 20
    return min(23, max(0, h))


def is_configured() -> bool:
    """Đã đủ thông tin để gửi email chưa (có tài khoản + app password + nơi nhận)."""
    return bool(_user() and _password() and _recipient())


# ── Dựng nội dung báo cáo ─────────────────────────────────────────────────────

def _resolve_day(day: str | None) -> str:
    """None/'today' → hôm nay; 'yesterday' → hôm qua; hoặc chuỗi YYYY-MM-DD."""
    if not day or day == "today":
        return date.today().isoformat()
    if day == "yesterday":
        return (date.today() - timedelta(days=1)).isoformat()
    return day


def _pretty_day(day: str) -> str:
    try:
        return datetime.strptime(day, "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return day


def _step_label(step: dict) -> str:
    t = step.get("type")
    if t == "lesson":
        return f"Học {ss.get_subject_label(step.get('subject', ''))}"
    if t == "exercise":
        return f"Bài tập {ss.get_subject_label(step.get('subject', ''))}"
    if t == "homework":
        return step.get("label", "Làm bài tập")
    if t == "break":
        return step.get("label", "Giờ nghỉ")
    if t == "entertainment":
        return "Giải trí"
    if t == "music":
        return "Nghe nhạc"
    if t == "reading":
        return step.get("label", "Đọc sách")
    return "Hoàn thành"


def collect_report(day: str | None = None) -> dict:
    """Gom dữ liệu báo cáo cho một ngày (thuần dict, dễ test/serialize)."""
    day = _resolve_day(day)
    child = ss.LEARNER_ID
    learner = ss.get_learner()
    name = learner.get("name") or learner.get("full_name") or child

    # 1) Kết quả học tập theo buổi (progress.json — giữ theo ngày)
    day_sessions = ps.get_day_sessions(day)
    sessions = []
    for sid in ss.all_session_ids():
        steps = ss.get_session_steps(sid)
        state = (day_sessions.get(sid) or {}).get(child, {})
        idx = int(state.get("step_index", 0))
        started = bool(state.get("started_at"))
        done = idx >= len(steps) and len(steps) > 0
        if done:
            status = "Đã xong"
        elif started or idx > 0:
            cur = _step_label(steps[idx]) if idx < len(steps) else ""
            status = f"Đang dở · {cur} ({idx + 1}/{len(steps)})"
        else:
            status = "Chưa bắt đầu"
        sessions.append({
            "label": ss.get_session_label(sid),
            "status": status,
            "done": done,
            "step_index": idx,
            "total_steps": len(steps),
        })

    # 2) Tiến độ từng môn (số bài đã học xong / tổng)
    subjects = []
    for s in subs.get_subjects():
        plan = ps.get_topic_plan(child, s["id"])
        subjects.append({
            "name": s["name"],
            "icon": s.get("icon", "📚"),
            "completed": plan.get("completed", -1) + 1,
            "total": s["lesson_count"],
        })

    # 3) Video đã xem trong ngày
    videos_today = [
        h for h in ps.get_history(child)
        if str(h.get("timestamp", "")).startswith(day)
    ]

    # 4) Nhật ký nhắc + hệ thống — CHỈ có nếu ngày báo cáo == ngày hiện tại
    #    (hai log này tự xoá khi sang ngày mới).
    is_today = (day == date.today().isoformat())
    reminder_entries = rl.get_today_entries() if is_today else []
    system = slog.get_today() if is_today else None

    return {
        "day": day,
        "day_pretty": _pretty_day(day),
        "learner_name": name,
        "sessions": sessions,
        "subjects": subjects,
        "videos_today": len(videos_today),
        "reminder_entries": reminder_entries,
        "logs_available": is_today,
        "system": system,
    }


def _render_text(r: dict) -> str:
    lines = [
        f"BÁO CÁO HỌC TẬP — {r['learner_name']}",
        f"Ngày: {r['day_pretty']}",
        "",
        "CÁC BUỔI HỌC:",
    ]
    for s in r["sessions"]:
        lines.append(f"  - {s['label']}: {s['status']}")
    lines += ["", "TIẾN ĐỘ MÔN HỌC:"]
    for s in r["subjects"]:
        lines.append(f"  - {s['icon']} {s['name']}: {s['completed']}/{s['total']} bài")
    lines += ["", f"Video đã xem trong ngày: {r['videos_today']}"]

    if r["logs_available"]:
        lines += ["", f"NHẬT KÝ NHẮC ({len(r['reminder_entries'])} sự kiện):"]
        for e in r["reminder_entries"]:
            lines.append(f"  [{e.get('time', '')}] {e.get('case_label', '')}: {e.get('message', '')}")
        if r["system"]:
            c = r["system"]["counts"]
            lines += ["", "HỆ THỐNG:",
                      f"  Trạng thái: {r['system']['status']}",
                      f"  Thông tin: {c.get('info', 0)} · Cảnh báo: {c.get('warning', 0)} · Lỗi: {c.get('error', 0)}"]
    else:
        lines += ["", "(Nhật ký nhắc/hệ thống chỉ lưu trong ngày nên không có cho ngày quá khứ.)"]
    return "\n".join(lines)


def _render_html(r: dict) -> str:
    def rows_sessions():
        return "".join(
            f"<tr><td style='padding:6px 12px;border-bottom:1px solid #eee'>{escape(s['label'])}</td>"
            f"<td style='padding:6px 12px;border-bottom:1px solid #eee'>{escape(s['status'])}</td></tr>"
            for s in r["sessions"]
        ) or "<tr><td colspan='2' style='padding:6px 12px;color:#888'>Không có buổi nào.</td></tr>"

    def rows_subjects():
        return "".join(
            f"<tr><td style='padding:6px 12px;border-bottom:1px solid #eee'>{escape(s['icon'])} {escape(s['name'])}</td>"
            f"<td style='padding:6px 12px;border-bottom:1px solid #eee'>{s['completed']}/{s['total']} bài</td></tr>"
            for s in r["subjects"]
        ) or "<tr><td colspan='2' style='padding:6px 12px;color:#888'>Chưa có môn nào.</td></tr>"

    def reminder_block():
        if not r["logs_available"]:
            return ("<p style='color:#888;font-style:italic'>Nhật ký nhắc / hệ thống chỉ lưu "
                    "trong ngày nên không có cho ngày quá khứ.</p>")
        entries = "".join(
            f"<li><b>{escape(str(e.get('time', '')))}</b> — {escape(str(e.get('case_label', '')))}: "
            f"{escape(str(e.get('message', '')))}</li>"
            for e in r["reminder_entries"]
        ) or "<li style='color:#888'>Không có lời nhắc nào — bé học đúng giờ 🎉</li>"
        sys_html = ""
        if r["system"]:
            c = r["system"]["counts"]
            status_color = {"ok": "#16a34a", "warning": "#d97706", "error": "#dc2626"}.get(r["system"]["status"], "#555")
            sys_html = (
                f"<h3 style='margin:20px 0 8px'>🩺 Hệ thống</h3>"
                f"<p>Trạng thái: <b style='color:{status_color}'>{escape(r['system']['status'])}</b> · "
                f"Thông tin {c.get('info', 0)} · Cảnh báo {c.get('warning', 0)} · Lỗi {c.get('error', 0)}</p>"
            )
        return (f"<h3 style='margin:20px 0 8px'>🔔 Nhật ký nhắc ({len(r['reminder_entries'])})</h3>"
                f"<ul style='margin:0;padding-left:20px;line-height:1.6'>{entries}</ul>{sys_html}")

    return f"""\
<div style="font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;max-width:640px;margin:0 auto;color:#222">
  <div style="background:#4f46e5;color:#fff;padding:20px 24px;border-radius:12px 12px 0 0">
    <h2 style="margin:0">📚 Báo cáo học tập — {escape(r['learner_name'])}</h2>
    <div style="opacity:.9;margin-top:4px">Ngày {escape(r['day_pretty'])}</div>
  </div>
  <div style="border:1px solid #eee;border-top:none;border-radius:0 0 12px 12px;padding:20px 24px">
    <h3 style="margin:0 0 8px">🕐 Các buổi học</h3>
    <table style="width:100%;border-collapse:collapse;font-size:14px">{rows_sessions()}</table>
    <h3 style="margin:20px 0 8px">📈 Tiến độ môn học</h3>
    <table style="width:100%;border-collapse:collapse;font-size:14px">{rows_subjects()}</table>
    <p style="margin:16px 0 0">🎬 Video đã xem trong ngày: <b>{r['videos_today']}</b></p>
    {reminder_block()}
    <p style="margin-top:24px;color:#aaa;font-size:12px">Trợ lý Suri tự động gửi.</p>
  </div>
</div>"""


# ── Gửi ────────────────────────────────────────────────────────────────────────

def send_email(subject: str, html_body: str, text_body: str) -> bool:
    """Gửi 1 email qua Gmail SMTP. Trả True nếu thành công."""
    if not is_configured():
        log.warning("Email chưa cấu hình (thiếu SURI_GMAIL_USER / SURI_GMAIL_APP_PASSWORD).")
        return False
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = _user()
    msg["To"] = _recipient()
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    try:
        ctx = ssl.create_default_context()
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ctx, timeout=30) as server:
            server.login(_user(), _password())
            server.sendmail(_user(), [_recipient()], msg.as_string())
        log.info(f"Đã gửi email báo cáo tới {_recipient()}.")
        return True
    except smtplib.SMTPAuthenticationError:
        log.error("Gửi email thất bại: sai App Password hoặc chưa bật xác minh 2 bước.")
        slog.error("email", "Gửi email thất bại: sai App Password (SURI_GMAIL_APP_PASSWORD).")
        return False
    except Exception as e:
        log.error(f"Gửi email thất bại: {e}")
        slog.error("email", f"Gửi email thất bại: {e}")
        return False


def send_daily_report(day: str | None = None) -> bool:
    """Dựng + gửi báo cáo học tập cho một ngày (mặc định hôm nay)."""
    r = collect_report(day)
    subject = f"[Suri] Báo cáo học tập {r['day_pretty']} — {r['learner_name']}"
    ok = send_email(subject, _render_html(r), _render_text(r))
    if ok:
        slog.info("email", f"Đã gửi báo cáo học tập ngày {r['day_pretty']}.")
    return ok
