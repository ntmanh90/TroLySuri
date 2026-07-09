import asyncio
import json
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.logger import get_logger, setup_logging
from app.schemas import (
    AskRequest, AskResponse,
    DashboardResponse, DashboardChild, SubjectProgress, SessionStatus,
    StepCurrentResponse, ChildActionRequest, StepActionResponse,
    LessonListResponse, LessonListItem, LessonPlanRequest,
    RemindAckRequest, ReminderLogEntry,
    EntertainmentStatusResponse,
    EntTopic, EntTopicsResponse, AddVideoRequest, VoiceSelectRequest, VoiceSelectResponse,
    LearnerProfile, Subject, SubjectsResponse, SubjectCreateRequest, AddLessonRequest,
)
from app.services import claude_client
from app.services.claude_client import ask_claude
from app.services import youtube_service
from app.services.youtube_service import search_youtube
from app.services import subjects_service as subs
from app.services import progress_service as ps
from app.services import session_service as ss
from app.services import video_service as vs
from app.services import entertainment_topics_service as ets
from app.services import music_topics_service as mts
from app.services import reminder_service as rs
from app.services import reminder_log_service as rl
from app.services import reminder_scheduler
from app.services import kiosk_service
from app.services import system_log_service as slog
from app.services import email_service

log = get_logger()

DATA_DIR = Path(__file__).parent.parent / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
# Bản frontend đã build (chỉ có trong gói deploy tự chứa). Khi tồn tại, FastAPI
# phục vụ luôn giao diện trên cùng cổng :8000 (cùng origin → không cần proxy/CORS).
# Khi chạy dev bình thường, thư mục này không có nên hành vi cũ giữ nguyên.
WEB_DIR = Path(__file__).parent.parent / "web"


def _load_env():
    """Nạp biến môi trường từ backend/.env (nếu có) — vd cấu hình gửi email báo cáo.
    Không bắt buộc: thiếu file hoặc thiếu python-dotenv thì bỏ qua, dùng env sẵn có."""
    try:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).parent.parent / ".env")
    except Exception:
        pass


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _load_env()
    setup_logging()
    log.info("Khoi dong Suri API...")
    slog.info("startup", "Suri API khởi động")
    ss.load_schedule()
    rs.migrate_reminders_into_schedule()
    log.info("Schedule loaded OK")
    reminder_task = asyncio.create_task(reminder_scheduler.run_loop())
    kiosk_task = asyncio.create_task(kiosk_service.run_loop())
    yield
    slog.info("shutdown", "Suri API tắt")
    for task in (reminder_task, kiosk_task):
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    kiosk_service.shutdown()


app = FastAPI(title="Suri API", version="3.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ảnh chủ đề giải trí do bố/mẹ tải lên (phục vụ qua proxy /api của Vite)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/api/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")


# ── Health ───────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    index = WEB_DIR / "index.html"
    if index.is_file():
        return FileResponse(index)
    return {"message": "Suri API v3 dang chay"}


# ── Original voice Q&A ───────────────────────────────────────────────────────

@app.post("/api/suri/ask", response_model=AskResponse)
def ask(request: AskRequest):
    text = request.text.strip()
    log.info(f"--- Yeu cau moi --- text=\"{text}\"")

    if not text:
        return AskResponse(type="error", text="Suri chưa nghe rõ, bạn nói lại nhé.")

    claude_result = ask_claude(text)
    response_type = claude_result.get("type", "error")
    response_text = claude_result.get("text", "Suri gặp lỗi.")

    if response_type == "youtube":
        query = claude_result.get("query", text)
        video_id = search_youtube(query)
        if video_id:
            return AskResponse(type="youtube", text=response_text, query=query, videoId=video_id)
        return AskResponse(type="error", text="Suri chưa tìm được video phù hợp, bạn thử nói tên video khác nhé.")

    return AskResponse(type=response_type, text=response_text)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _validate_child(child: str):
    if child not in ss.CHILDREN:
        raise HTTPException(404, detail=f"Unknown child: {child}")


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


def _first_lesson_index(session: str) -> int | None:
    for i, s in enumerate(ss.get_session_steps(session)):
        if s.get("type") == "lesson":
            return i
    return None


def _build_step(child: str, session: str) -> StepCurrentResponse:
    steps = ss.get_session_steps(session)
    state = ps.get_step_state(child, session)
    idx = state.get("step_index", 0)
    unlocked = ps.is_entertainment_unlocked(child, session)
    base = dict(
        child=child, session=session, session_label=ss.get_session_label(session),
        step_index=idx, total_steps=len(steps), entertainment_unlocked=unlocked,
    )

    if idx >= len(steps):
        return StepCurrentResponse(type="done", all_done=True, label="Xong rồi!", **base)

    step = steps[idx]
    t = step.get("type")
    resp = StepCurrentResponse(type=t, label=_step_label(step), **base)

    if t == "lesson":
        subject = step.get("subject", "")
        planned = ps.get_planned_index(child, subject)
        resp.subject = subject
        resp.subject_label = ss.get_subject_label(subject)
        resp.video = vs.get_current_topic_video(child, subject, planned)
        resp.is_first_lesson = (idx == _first_lesson_index(session))
    elif t == "exercise":
        subject = step.get("subject", "")
        planned = ps.get_planned_index(child, subject)
        resp.subject = subject
        resp.subject_label = ss.get_subject_label(subject)
        resp.exercises = vs.get_lesson_exercises(subject, planned)
        resp.started_at = ps.ensure_step_started(child, session)
    elif t == "homework":
        resp.minutes = step.get("minutes")
        resp.min_minutes = step.get("min_minutes", 0)
        resp.prompt = step.get("prompt", "")
        resp.started_at = ps.ensure_step_started(child, session)
    elif t == "break":
        resp.minutes = step.get("minutes")
        resp.started_at = ps.ensure_step_started(child, session)
    elif t == "entertainment":
        resp.minutes = step.get("minutes")
        resp.started_at = ps.ensure_step_started(child, session)
    elif t == "music":
        resp.minutes = step.get("minutes")
        resp.started_at = ps.ensure_step_started(child, session)
    elif t == "reading":
        resp.minutes = step.get("minutes")
        resp.started_at = ps.ensure_step_started(child, session)

    return resp


def _subject_progress_list(child: str) -> list[SubjectProgress]:
    out = []
    for s in subs.get_subjects():
        subj = s["id"]
        plan = ps.get_topic_plan(child, subj)
        out.append(SubjectProgress(
            subject=subj,
            label=s["name"],
            planned_number=plan.get("planned", 0) + 1,
            completed_number=plan.get("completed", -1) + 1,
            total=s["lesson_count"],
        ))
    return out


def _session_status_list(child: str, current_session: str) -> list[SessionStatus]:
    """Tình trạng học hôm nay theo từng buổi (động)."""
    out = []
    for session in ss.all_session_ids():
        steps = ss.get_session_steps(session)
        state = ps.get_step_state(child, session)
        idx = state.get("step_index", 0)
        started = ps.is_session_started(child, session)
        done = idx >= len(steps)
        cur_label = _step_label(steps[idx]) if idx < len(steps) else ""
        if done:
            status_label = "Đã xong"
        elif started or idx > 0:
            status_label = f"Đang học · {cur_label} ({idx + 1}/{len(steps)})"
        else:
            status_label = "Chưa bắt đầu"
        out.append(SessionStatus(
            session=session,
            session_label=ss.get_session_label(session),
            is_current=(session == current_session),
            started=started,
            done=done,
            step_index=idx,
            total_steps=len(steps),
            current_step_label=cur_label,
            status_label=status_label,
            steps=[
                {"type": s["type"], "subject": s.get("subject"), "label": _step_label(s)}
                for s in steps
            ],
        ))
    return out


# ── Dashboard ────────────────────────────────────────────────────────────────

@app.get("/api/dashboard", response_model=DashboardResponse)
def dashboard():
    session = ss.get_current_session()
    children = []
    for child in ss.CHILDREN:
        cfg = ss.get_child_config(child)
        state = ps.get_step_state(child, session)
        steps = ss.get_session_steps(session)
        idx = state.get("step_index", 0)
        cur_label = _step_label(steps[idx]) if idx < len(steps) else "Đã xong buổi học"
        children.append(DashboardChild(
            child=child,
            label=cfg["label"],
            grade=cfg["grade"],
            avatar=ss.get_learner().get("avatar", ""),
            session=session,
            session_label=ss.get_session_label(session),
            step_index=idx,
            current_step_label=cur_label,
            started=ps.is_session_started(child, session),
            entertainment_unlocked=ps.is_entertainment_unlocked(child, session),
            subjects=_subject_progress_list(child),
            sessions=_session_status_list(child, session),
        ))
    return DashboardResponse(
        session=session,
        session_label=ss.get_session_label(session),
        is_after_cutoff=ss.is_after_cutoff(session),
        children=children,
        reminder_log=[ReminderLogEntry(**e) for e in rl.get_today_entries()],
    )


# ── Step engine ──────────────────────────────────────────────────────────────

@app.get("/api/step/current/{child}", response_model=StepCurrentResponse)
def step_current(child: str):
    _validate_child(child)
    session = ss.get_current_session()
    return _build_step(child, session)


@app.post("/api/step/start", response_model=StepActionResponse)
def step_start(req: ChildActionRequest):
    _validate_child(req.child)
    session = ss.get_current_session()
    ps.mark_session_started(req.child, session)
    state = ps.get_step_state(req.child, session)
    return StepActionResponse(ok=True, step_index=state.get("step_index", 0))


@app.post("/api/step/complete", response_model=StepActionResponse)
def step_complete(req: ChildActionRequest):
    _validate_child(req.child)
    session = ss.get_current_session()
    steps = ss.get_session_steps(session)
    state = ps.get_step_state(req.child, session)
    idx = state.get("step_index", 0)

    if idx < len(steps):
        step = steps[idx]
        t = step.get("type")
        if t == "lesson":
            subject = step.get("subject", "")
            ps.mark_lesson_completed(req.child, subject)
            ps.add_history({"child": req.child, "subject": subject, "session": session, "watched": True})
        elif t == "homework":
            ps.set_homework_confirmed(req.child, session)
        ps.advance_step(req.child, session)

    new_state = ps.get_step_state(req.child, session)
    new_idx = new_state.get("step_index", 0)

    return StepActionResponse(
        ok=True,
        step_index=new_idx,
        entertainment_unlocked=ps.is_entertainment_unlocked(req.child, session),
        all_done=new_idx >= len(steps),
    )


# ── Lessons / lesson plan ────────────────────────────────────────────────────

@app.get("/api/lessons/{child}/{subject}", response_model=LessonListResponse)
def lessons(child: str, subject: str):
    _validate_child(child)
    topics = subs.get_lessons(subject)
    plan = ps.get_topic_plan(child, subject)
    planned = plan.get("planned", 0)
    completed = plan.get("completed", -1)
    items = [
        LessonListItem(
            number=i + 1,
            topic_id=t.get("id", ""),
            topic_name=t.get("title", "") or f"Bài {i + 1}",
            learning_goal=t.get("goal", ""),
            completed=(i <= completed),
            is_today=(i == planned),
        )
        for i, t in enumerate(topics)
    ]
    return LessonListResponse(
        child=child, subject=subject, subject_label=ss.get_subject_label(subject),
        planned_number=planned + 1, completed_number=completed + 1,
        total=len(topics), items=items,
    )


@app.post("/api/lesson-plan", response_model=LessonListResponse)
def set_lesson_plan(req: LessonPlanRequest):
    _validate_child(req.child)
    total = len(subs.get_lessons(req.subject))
    if total == 0:
        raise HTTPException(404, detail="No lessons for this subject")
    index = max(0, min(req.number - 1, total - 1))  # 1-based → 0-based, kẹp biên
    ps.set_planned_index(req.child, req.subject, index)
    return lessons(req.child, req.subject)


# ── Schedule / voice scripts ─────────────────────────────────────────────────

@app.get("/api/schedule")
def get_schedule():
    return ss.get_schedule()


@app.post("/api/schedule")
def save_schedule(body: dict = Body(...)):
    ss.save_schedule(body)
    return ss.get_schedule()


@app.get("/api/voice-scripts")
def get_voice_scripts():
    path = DATA_DIR / "voice_scripts.json"
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        log.error(f"Error loading voice_scripts.json: {e}")
        return {}


# ── Reminders ────────────────────────────────────────────────────────────────
# Cấu hình nhắc nay nằm trong thời khóa biểu (GET/POST /api/schedule); không còn
# endpoint /api/reminders riêng. Các route hiển thị/ack dưới đây giữ nguyên.

@app.get("/api/remind/current/{child}")
def remind_current(child: str):
    """Lời nhắc đang đến hạn để hiển thị ngay trên trang của bé (tôn trọng cap + hoãn)."""
    _validate_child(child)
    return reminder_scheduler.active_for(child) or {}


@app.post("/api/remind/ack")
def remind_ack(req: RemindAckRequest):
    """Bé bấm xác nhận → tạm hoãn lần nhắc kế tiếp."""
    _validate_child(req.child)
    reminder_scheduler.acknowledge(req.child, req.session, req.case)
    return {"ok": True}


@app.post("/api/remind/done")
def remind_done():
    """Trang /remind báo đã đọc xong lời nhắc → đóng cửa sổ nhắc."""
    reminder_scheduler.on_remind_done()
    return {"ok": True}


# ── Nhật ký hệ thống ──────────────────────────────────────────────────────────

@app.get("/api/system-log")
def get_system_log():
    """Nhật ký hệ thống hôm nay (trạng thái, lỗi, nhịp tim) cho tab Admin."""
    return slog.get_today()


# ── Báo cáo học tập qua email ──────────────────────────────────────────────────

@app.get("/api/report/preview")
def report_preview(day: str | None = None):
    """Xem trước dữ liệu báo cáo (day = today/yesterday/YYYY-MM-DD)."""
    return {"configured": email_service.is_configured(), **email_service.collect_report(day)}


@app.post("/api/report/send")
def report_send(day: str | None = None):
    """Gửi ngay báo cáo học tập vào Gmail đã cấu hình (day mặc định hôm nay)."""
    if not email_service.is_configured():
        raise HTTPException(400, detail="Chưa cấu hình email (SURI_GMAIL_USER / SURI_GMAIL_APP_PASSWORD).")
    ok = email_service.send_daily_report(day)
    if not ok:
        raise HTTPException(502, detail="Gửi email thất bại — kiểm tra App Password và nhật ký hệ thống.")
    return {"ok": True}


# ── Entertainment ─────────────────────────────────────────────────────────────

@app.get("/api/entertainment/status/{child}", response_model=EntertainmentStatusResponse)
def entertainment_status(child: str):
    _validate_child(child)
    session = ss.get_current_session()
    unlocked = ps.is_entertainment_unlocked(child, session)
    after_cutoff = ss.is_after_cutoff(session)

    if not unlocked:
        return EntertainmentStatusResponse(
            unlocked=False, minutes=None, music_only=after_cutoff,
            message="Con cần hoàn thành bài học trước nhé.",
        )

    state = ps.get_step_state(child, session)
    steps = ss.get_session_steps(session)
    idx = state.get("step_index", 0)
    minutes = steps[idx].get("minutes") if idx < len(steps) and steps[idx].get("type") == "entertainment" else None

    if after_cutoff:
        return EntertainmentStatusResponse(
            unlocked=True, minutes=minutes, music_only=True,
            started_at=state.get("step_started_at"),
            message="Đã qua giờ xem, chỉ nghe nhạc thôi nhé.",
        )

    return EntertainmentStatusResponse(
        unlocked=True, minutes=minutes, music_only=False,
        started_at=state.get("step_started_at"),
        message=f"Con có {minutes} phút giải trí!" if minutes else "Giờ giải trí!",
    )


# ── Entertainment topics (kho do bố/mẹ tạo) ───────────────────────────────────

def _validate_bucket(bucket: str):
    """Ngăn lưu chủ đề: khoi / khoa / all (kho dùng chung)."""
    if bucket not in ets.BUCKETS:
        raise HTTPException(404, detail=f"Unknown bucket: {bucket}")


@app.get("/api/entertainment/topics/{bucket}", response_model=EntTopicsResponse)
def ent_topics(bucket: str):
    """Quản lý (admin): danh sách chủ đề của MỘT ngăn (khoi/khoa/all)."""
    _validate_bucket(bucket)
    return EntTopicsResponse(child=bucket, topics=ets.get_topics(bucket))


@app.get("/api/entertainment/browse/{child}", response_model=EntTopicsResponse)
def ent_browse(child: str):
    """Góc nhìn của BÉ: kho chung ("all") + kho riêng, gộp & đánh số liền mạch."""
    _validate_child(child)
    return EntTopicsResponse(child=child, topics=ets.get_topics_for_child(child))


@app.post("/api/entertainment/topics/{bucket}", response_model=EntTopic)
async def ent_topic_create(bucket: str, name: str = Form(...), image: UploadFile | None = File(None)):
    _validate_bucket(bucket)
    image_url = ""
    if image is not None and image.filename:
        ext = Path(image.filename).suffix.lower() or ".png"
        fname = f"{secrets.token_hex(6)}{ext}"
        dest = UPLOADS_DIR / fname
        with open(dest, "wb") as f:
            f.write(await image.read())
        image_url = f"/api/uploads/{fname}"
    return ets.add_topic(bucket, name, image_url)


@app.delete("/api/entertainment/topics/{bucket}/{topic_id}")
def ent_topic_delete(bucket: str, topic_id: str):
    _validate_bucket(bucket)
    if not ets.delete_topic(bucket, topic_id):
        raise HTTPException(404, detail="Topic not found")
    return {"ok": True}


@app.post("/api/entertainment/topics/{bucket}/{topic_id}/videos")
def ent_video_add(bucket: str, topic_id: str, req: AddVideoRequest):
    _validate_bucket(bucket)
    meta = youtube_service.fetch_video_meta(req.url)
    if not meta.get("youtube_id"):
        raise HTTPException(400, detail="Link YouTube không hợp lệ")
    video = ets.add_video(bucket, topic_id, req.url, meta["title"], meta["youtube_id"])
    if video is None:
        raise HTTPException(404, detail="Topic not found")
    return video


@app.delete("/api/entertainment/topics/{bucket}/{topic_id}/videos/{video_id}")
def ent_video_delete(bucket: str, topic_id: str, video_id: str):
    _validate_bucket(bucket)
    if not ets.delete_video(bucket, topic_id, video_id):
        raise HTTPException(404, detail="Video not found")
    return {"ok": True}


@app.post("/api/entertainment/topics/{bucket}/{topic_id}/videos/{video_id}/view")
def ent_video_view(bucket: str, topic_id: str, video_id: str):
    """Bé bấm xem một video → tăng số lần xem (thống kê sở thích)."""
    _validate_bucket(bucket)
    views = ets.record_view(bucket, topic_id, video_id)
    if views is None:
        raise HTTPException(404, detail="Video not found")
    return {"ok": True, "views": views}


@app.post("/api/entertainment/voice-select", response_model=VoiceSelectResponse)
def ent_voice_select(req: VoiceSelectRequest):
    _validate_child(req.child)

    # Dựng danh sách lựa chọn đang hiển thị cho bé (kho chung + kho riêng đã gộp)
    if req.level == "videos":
        topic = ets.get_topic_for_child(req.child, req.topic_id) if req.topic_id else None
        items = topic["videos"] if topic else []
        options = [{"number": v["number"], "name": v["title"] or f"Video {v['number']}"} for v in items]
    else:  # topics
        items = ets.get_topics_for_child(req.child)
        options = [{"number": t["number"], "name": t["name"] or f"Chủ đề {t['number']}"} for t in items]

    result = claude_client.choose_entertainment(req.text, options, req.level)
    action = result.get("action", "unknown")
    text = result.get("text", "Suri chưa hiểu rõ, con nói lại nhé.")

    if action == "select":
        number = result.get("number")
        match = next((it for it in items if it.get("number") == number), None)
        if not match:
            return VoiceSelectResponse(action="unknown", text="Suri chưa hiểu rõ, con nói lại tên hoặc số nhé.")
        name = match.get("name") if req.level == "topics" else (match.get("title") or f"Video {number}")
        return VoiceSelectResponse(
            action="select", number=number, target_id=match.get("id"), target_name=name, text=text,
        )
    if action == "back":
        return VoiceSelectResponse(action="back", text=text)
    return VoiceSelectResponse(action="unknown", text=text)


# ── Nghe nhạc (kho nhạc riêng, tách với giải trí video) ───────────────────────

def _validate_music_bucket(bucket: str):
    if bucket not in mts.BUCKETS:
        raise HTTPException(404, detail=f"Unknown bucket: {bucket}")


@app.get("/api/music/topics/{bucket}", response_model=EntTopicsResponse)
def music_topics(bucket: str):
    """Quản lý (admin): danh sách chủ đề nhạc của MỘT ngăn ("all")."""
    _validate_music_bucket(bucket)
    return EntTopicsResponse(child=bucket, topics=mts.get_topics(bucket))


@app.get("/api/music/browse/{child}", response_model=EntTopicsResponse)
def music_browse(child: str):
    """Góc nhìn của BÉ: kho nhạc, đánh số liền mạch."""
    _validate_child(child)
    return EntTopicsResponse(child=child, topics=mts.get_topics_for_child(child))


@app.post("/api/music/topics/{bucket}", response_model=EntTopic)
async def music_topic_create(bucket: str, name: str = Form(...), image: UploadFile | None = File(None)):
    _validate_music_bucket(bucket)
    image_url = await _save_upload(image)
    return mts.add_topic(bucket, name, image_url)


@app.delete("/api/music/topics/{bucket}/{topic_id}")
def music_topic_delete(bucket: str, topic_id: str):
    _validate_music_bucket(bucket)
    if not mts.delete_topic(bucket, topic_id):
        raise HTTPException(404, detail="Topic not found")
    return {"ok": True}


@app.post("/api/music/topics/{bucket}/{topic_id}/videos")
def music_video_add(bucket: str, topic_id: str, req: AddVideoRequest):
    _validate_music_bucket(bucket)
    meta = youtube_service.fetch_video_meta(req.url)
    if not meta.get("youtube_id"):
        raise HTTPException(400, detail="Link YouTube không hợp lệ")
    video = mts.add_video(bucket, topic_id, req.url, meta["title"], meta["youtube_id"])
    if video is None:
        raise HTTPException(404, detail="Topic not found")
    return video


@app.delete("/api/music/topics/{bucket}/{topic_id}/videos/{video_id}")
def music_video_delete(bucket: str, topic_id: str, video_id: str):
    _validate_music_bucket(bucket)
    if not mts.delete_video(bucket, topic_id, video_id):
        raise HTTPException(404, detail="Video not found")
    return {"ok": True}


@app.post("/api/music/topics/{bucket}/{topic_id}/videos/{video_id}/view")
def music_video_view(bucket: str, topic_id: str, video_id: str):
    """Bé bấm nghe một bài → tăng số lần nghe (thống kê sở thích)."""
    _validate_music_bucket(bucket)
    views = mts.record_view(bucket, topic_id, video_id)
    if views is None:
        raise HTTPException(404, detail="Video not found")
    return {"ok": True, "views": views}


@app.post("/api/music/voice-select", response_model=VoiceSelectResponse)
def music_voice_select(req: VoiceSelectRequest):
    _validate_child(req.child)

    if req.level == "videos":
        topic = mts.get_topic_for_child(req.child, req.topic_id) if req.topic_id else None
        items = topic["videos"] if topic else []
        options = [{"number": v["number"], "name": v["title"] or f"Bài {v['number']}"} for v in items]
    else:  # topics
        items = mts.get_topics_for_child(req.child)
        options = [{"number": t["number"], "name": t["name"] or f"Chủ đề {t['number']}"} for t in items]

    result = claude_client.choose_entertainment(req.text, options, req.level)
    action = result.get("action", "unknown")
    text = result.get("text", "Suri chưa hiểu rõ, con nói lại nhé.")

    if action == "select":
        number = result.get("number")
        match = next((it for it in items if it.get("number") == number), None)
        if not match:
            return VoiceSelectResponse(action="unknown", text="Suri chưa hiểu rõ, con nói lại tên hoặc số nhé.")
        name = match.get("name") if req.level == "topics" else (match.get("title") or f"Bài {number}")
        return VoiceSelectResponse(
            action="select", number=number, target_id=match.get("id"), target_name=name, text=text,
        )
    if action == "back":
        return VoiceSelectResponse(action="back", text=text)
    return VoiceSelectResponse(action="unknown", text=text)


# ── Upload helper ──────────────────────────────────────────────────────────────

async def _save_upload(image: UploadFile | None) -> str:
    if image is None or not image.filename:
        return ""
    ext = Path(image.filename).suffix.lower() or ".png"
    fname = f"{secrets.token_hex(6)}{ext}"
    dest = UPLOADS_DIR / fname
    with open(dest, "wb") as f:
        f.write(await image.read())
    return f"/api/uploads/{fname}"


# ── Hồ sơ người học ───────────────────────────────────────────────────────────

@app.get("/api/learner", response_model=LearnerProfile)
def get_learner():
    return LearnerProfile(**ss.get_learner())


@app.post("/api/learner", response_model=LearnerProfile)
async def save_learner(
    full_name: str = Form(...),
    name: str = Form(""),
    grade: int = Form(1),
    avatar: UploadFile | None = File(None),
):
    short = (name or "").strip() or full_name.strip().split()[-1]
    payload = {"full_name": full_name.strip(), "name": short, "grade": grade}
    avatar_url = await _save_upload(avatar)
    if avatar_url:
        payload["avatar"] = avatar_url
    return LearnerProfile(**ss.save_learner(payload))


# ── Môn học / bài giảng / bài tập (admin tự tạo) ──────────────────────────────

@app.get("/api/subjects", response_model=SubjectsResponse)
def list_subjects():
    return SubjectsResponse(subjects=subs.get_subjects())


@app.post("/api/subjects", response_model=Subject)
def create_subject(req: SubjectCreateRequest):
    if not req.name.strip():
        raise HTTPException(400, detail="Thiếu tên môn")
    return subs.add_subject(req.name, req.icon)


@app.put("/api/subjects/{subject_id}", response_model=Subject)
def edit_subject(subject_id: str, req: SubjectCreateRequest):
    out = subs.update_subject(subject_id, name=req.name, icon=req.icon)
    if out is None:
        raise HTTPException(404, detail="Subject not found")
    return out


@app.delete("/api/subjects/{subject_id}")
def remove_subject(subject_id: str):
    if not subs.delete_subject(subject_id):
        raise HTTPException(404, detail="Subject not found")
    return {"ok": True}


@app.post("/api/subjects/{subject_id}/lessons")
def add_lesson(subject_id: str, req: AddLessonRequest):
    # Link playlist → lấy toàn bộ video trong playlist, thêm thành nhiều bài
    if youtube_service.is_playlist_url(req.url):
        videos = youtube_service.fetch_playlist_videos(req.url)
        if not videos:
            raise HTTPException(400, detail="Không lấy được video nào từ playlist")
        added = subs.add_lessons(subject_id, videos, req.goal)
        if added is None:
            raise HTTPException(404, detail="Subject not found")
        return {"added": len(added), "lessons": added}

    # Link 1 video
    meta = youtube_service.fetch_video_meta(req.url)
    if not meta.get("youtube_id"):
        raise HTTPException(400, detail="Link YouTube không hợp lệ")
    lesson = subs.add_lesson(subject_id, req.url, meta["title"], meta["youtube_id"], req.goal)
    if lesson is None:
        raise HTTPException(404, detail="Subject not found")
    return {"added": 1, "lessons": [lesson]}


@app.delete("/api/subjects/{subject_id}/lessons/{lesson_id}")
def remove_lesson(subject_id: str, lesson_id: str):
    if not subs.delete_lesson(subject_id, lesson_id):
        raise HTTPException(404, detail="Lesson not found")
    return {"ok": True}


@app.post("/api/subjects/{subject_id}/lessons/{lesson_id}/exercises")
async def add_exercise(
    subject_id: str, lesson_id: str,
    title: str = Form(""), content: str = Form(""),
    image: UploadFile | None = File(None),
):
    image_url = await _save_upload(image)
    ex = subs.add_exercise(subject_id, lesson_id, title, content, image_url)
    if ex is None:
        raise HTTPException(404, detail="Lesson not found")
    return ex


@app.put("/api/subjects/{subject_id}/lessons/{lesson_id}/exercises/{exercise_id}")
async def edit_exercise(
    subject_id: str, lesson_id: str, exercise_id: str,
    title: str = Form(None), content: str = Form(None),
    image: UploadFile | None = File(None),
):
    image_url = await _save_upload(image)
    ex = subs.update_exercise(
        subject_id, lesson_id, exercise_id,
        title=title, content=content, image=image_url or None,
    )
    if ex is None:
        raise HTTPException(404, detail="Exercise not found")
    return ex


@app.delete("/api/subjects/{subject_id}/lessons/{lesson_id}/exercises/{exercise_id}")
def remove_exercise(subject_id: str, lesson_id: str, exercise_id: str):
    if not subs.delete_exercise(subject_id, lesson_id, exercise_id):
        raise HTTPException(404, detail="Exercise not found")
    return {"ok": True}


# ── Phục vụ giao diện đã build (chỉ trong gói deploy) ─────────────────────────
# Đăng ký SAU CÙNG để mọi route /api ở trên luôn được ưu tiên. Trả file tĩnh nếu
# tồn tại, còn lại trả index.html để React Router xử lý (/admin, /tong-quan...).
if WEB_DIR.is_dir():
    _WEB_ROOT = WEB_DIR.resolve()

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        candidate = (_WEB_ROOT / full_path).resolve()
        if (
            full_path
            and str(candidate).startswith(str(_WEB_ROOT))
            and candidate.is_file()
        ):
            return FileResponse(candidate)
        return FileResponse(_WEB_ROOT / "index.html")
