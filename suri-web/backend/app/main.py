from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.logger import get_logger, setup_logging
from app.schemas import (
    AskRequest, AskResponse,
    SessionStatusResponse, ChildStatus,
    TopicVideoResponse,
    LessonWatchedRequest, LessonWatchedResponse,
    QuizGenerateRequest, QuizGenerateResponse, QuizQuestion,
    QuizSubmitRequest, QuizSubmitResponse,
    ProgressResponse,
    EntertainmentStatusResponse, EntertainmentVideosResponse,
    RandomVideoItem, RandomVideosResponse,
)
from app.services.claude_client import ask_claude
from app.services.youtube_service import search_youtube
from app.services import csv_loader
from app.services import progress_service as ps
from app.services import session_service as ss
from app.services import video_service as vs
from app.services import quiz_service as qs
from app.services import entertainment_service as es

log = get_logger()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    setup_logging()
    log.info("Khoi dong Suri API...")
    csv_loader.load_all()
    log.info("CSV data loaded OK")
    yield


app = FastAPI(title="Suri API", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health ───────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {"message": "Suri API v2 dang chay"}


# ── Original voice Q&A ───────────────────────────────────────────────────────

@app.post("/api/suri/ask", response_model=AskResponse)
def ask(request: AskRequest):
    text = request.text.strip()
    log.info("--- Yeu cau moi ---")
    log.info(f"[1] Nhan text: \"{text}\"")

    if not text:
        log.warning("[!] Text rong, tra loi ngay")
        return AskResponse(type="error", text="Suri chưa nghe rõ, bạn nói lại nhé.")

    log.info("[2] Gui sang Claude CLI de phan tich...")
    claude_result = ask_claude(text)
    log.info(f"[3] Claude tra ve: {claude_result}")

    response_type = claude_result.get("type", "error")
    response_text = claude_result.get("text", "Suri gap loi.")

    if response_type == "youtube":
        query = claude_result.get("query", text)
        log.info(f"[4] Intent = youtube | query = \"{query}\"")
        log.info("[5] Tim video tren YouTube...")
        video_id = search_youtube(query)

        if video_id:
            log.info(f"[6] Tim duoc video: {video_id}")
            return AskResponse(type="youtube", text=response_text, query=query, videoId=video_id)
        else:
            log.warning("[6] Khong tim duoc video phu hop")
            return AskResponse(type="error", text="Suri chưa tìm được video phù hợp, bạn thử nói tên video khác nhé.")

    log.info(f"[4] Intent = {response_type} | Tra loi: \"{response_text}\"")
    return AskResponse(type=response_type, text=response_text)


# ── Session / Dashboard ──────────────────────────────────────────────────────

@app.get("/api/session/current", response_model=SessionStatusResponse)
def get_session_current():
    session = ss.get_current_session()
    session_info = ss.SESSIONS[session]
    after_cutoff = ss.is_after_cutoff(session)

    def child_status(child: str) -> ChildStatus:
        cfg = ss.CHILD_CONFIG[child]
        subjects = ss.get_session_subjects(session)
        session_data = ps.get_session_status(session)

        done_map: dict[str, bool] = {}
        for subj in subjects:
            if subj == "toan":
                done_map[subj] = session_data.get("math_done", {}).get(child, False)
            elif subj == "tieng_viet":
                done_map[subj] = session_data.get("viet_done", {}).get(child, False)
            elif subj == "tieng_anh":
                done_map[subj] = session_data.get("english_done", {}).get(child, False)
            elif subj == "ky_nang":
                done_map[subj] = session_data.get("comm_done", False)

        topic_indices: dict[str, int] = {}
        for subj in ["toan", "tieng_viet", "tieng_anh"]:
            topic_indices[subj] = ps.get_topic_index(child, subj)
        if child == "khoi":
            topic_indices["ky_nang"] = ps.get_topic_index("chung", "ky_nang")

        return ChildStatus(
            child=child,
            label=cfg["label"],
            grade=cfg["grade"],
            subjects_done=done_map,
            topic_indices=topic_indices,
        )

    unlocked, minutes = ps.is_entertainment_unlocked(session)

    return SessionStatusResponse(
        session=session,
        session_label=session_info["label"],
        subjects=ss.get_session_subjects(session),
        is_after_cutoff=after_cutoff,
        khoi=child_status("khoi"),
        khoa=child_status("khoa"),
        entertainment_unlocked=unlocked,
        entertainment_minutes=minutes if minutes else None,
    )


# ── Lesson / Video ───────────────────────────────────────────────────────────

@app.get("/api/topic/current/{child}/{subject}", response_model=TopicVideoResponse)
def get_current_topic(child: str, subject: str):
    actual_child = "chung" if subject == "ky_nang" else child
    index = ps.get_topic_index(actual_child, subject)
    data = vs.get_current_topic_video(actual_child, subject, index)
    if not data:
        raise HTTPException(404, detail=f"No topic found for {child}/{subject}")
    data["child"] = child
    data["subject"] = subject
    return TopicVideoResponse(**data)


@app.get("/api/video/{child}/{subject}/{topic_id}", response_model=TopicVideoResponse)
def get_video(child: str, subject: str, topic_id: str):
    actual_child = "chung" if subject == "ky_nang" else child
    index = ps.get_topic_index(actual_child, subject)
    data = vs.get_lesson_video(actual_child, subject, topic_id)
    if not data:
        raise HTTPException(404, detail=f"Video not found: {topic_id}")
    data["child"] = child
    data["subject"] = subject
    data["index"] = index
    data["total"] = len(csv_loader.get_topics(actual_child, subject))
    return TopicVideoResponse(**data)


@app.post("/api/lesson/watched", response_model=LessonWatchedResponse)
def lesson_watched(req: LessonWatchedRequest):
    actual_child = "chung" if req.subject == "ky_nang" else req.child
    session = ss.get_current_session()
    subject_key = _subject_to_key(req.subject)

    log.info(f"Lesson watched: {req.child}/{req.subject}/{req.topic_id} | session={session}")

    # Đánh dấu môn đã học xong cho bé này
    ps.mark_subject_done(session, subject_key, req.child, score=0)

    # Tự động chuyển sang bài tiếp theo
    ps.advance_topic(actual_child, req.subject)
    topic_advanced = True

    # Ghi lịch sử
    ps.add_history({
        "child": req.child,
        "subject": req.subject,
        "topic_id": req.topic_id,
        "watched": True,
    })

    # Kiểm tra mở khoá giải trí
    unlocked, minutes = ps.is_entertainment_unlocked(session)
    log.info(f"After watch: entertainment_unlocked={unlocked} minutes={minutes}")

    return LessonWatchedResponse(
        ok=True,
        message="Đã ghi nhận xem xong!",
        topic_advanced=topic_advanced,
        entertainment_unlocked=unlocked,
        entertainment_minutes=minutes if minutes else None,
    )


# ── Quiz ─────────────────────────────────────────────────────────────────────

@app.post("/api/quiz/generate", response_model=QuizGenerateResponse)
def quiz_generate(req: QuizGenerateRequest):
    actual_child = "chung" if req.subject == "ky_nang" else req.child
    cfg = ss.get_child_config(actual_child)
    count = cfg["question_count"]
    grade = ss.CHILD_CONFIG[req.child]["grade"]

    topic = csv_loader.get_topic_by_id(actual_child, req.subject, req.topic_id)
    if not topic:
        # Fallback: use topic name from current index
        idx = ps.get_topic_index(actual_child, req.subject)
        topic = csv_loader.get_topic_at_index(actual_child, req.subject, idx)

    if not topic:
        raise HTTPException(404, detail="Topic not found")

    topic_name = topic.get("topic_name", req.topic_id)
    learning_goal = topic.get("learning_goal", "")

    log.info(f"Generating quiz: {req.child}/{req.subject} | {count}q | topic={topic_name}")
    raw_questions = qs.generate_quiz(topic_name, learning_goal, grade, count)

    if not raw_questions:
        raise HTTPException(500, detail="Claude failed to generate quiz")

    questions = [
        QuizQuestion(
            stem=q.get("stem", ""),
            options=q.get("options", []),
            correct_index=q.get("correct_index", 0),
            hint=q.get("hint", ""),
        )
        for q in raw_questions
    ]

    return QuizGenerateResponse(
        child=req.child,
        subject=req.subject,
        topic_id=req.topic_id,
        topic_name=topic_name,
        questions=questions,
    )


@app.post("/api/quiz/submit", response_model=QuizSubmitResponse)
def quiz_submit(req: QuizSubmitRequest):
    actual_child = "chung" if req.subject == "ky_nang" else req.child
    cfg = ss.get_child_config(actual_child)

    topic = csv_loader.get_topic_by_id(actual_child, req.subject, req.topic_id)
    topic_name = topic.get("topic_name", req.topic_id) if topic else req.topic_id

    # Score first-attempt answers (compare against questions from cache if available,
    # but since we don't cache questions server-side, trust the submitted count)
    correct = sum(1 for a in req.first_attempt_answers if a >= 0)  # -1 = wrong first try
    total = len(req.first_attempt_answers)

    passed_session = correct >= cfg["session_pass"]
    passed_topic = correct >= cfg["topic_pass"]

    session = ss.get_current_session()
    subject_key = _subject_to_key(req.subject)

    # Update progress
    score_value = correct
    ps.mark_subject_done(session, subject_key, req.child, score=score_value)

    if passed_topic:
        ps.advance_topic(actual_child, req.subject)

    ps.add_history({
        "child": req.child,
        "subject": req.subject,
        "topic_id": req.topic_id,
        "topic_name": topic_name,
        "correct": correct,
        "total": total,
        "session_completed": passed_session,
        "topic_passed": passed_topic,
    })

    unlocked, minutes = ps.is_entertainment_unlocked(session)

    log.info(f"Quiz submit: {req.child}/{req.subject} | {correct}/{total} | passed_session={passed_session} | unlocked={unlocked}")

    return QuizSubmitResponse(
        child=req.child,
        correct=correct,
        total=total,
        passed_session=passed_session,
        passed_topic=passed_topic,
        session_key=session,
        subject_key=subject_key,
        entertainment_unlocked=unlocked,
        entertainment_minutes=minutes if minutes else None,
    )


def _subject_to_key(subject: str) -> str:
    mapping = {
        "toan": "math_done",
        "tieng_viet": "viet_done",
        "tieng_anh": "english_done",
        "ky_nang": "comm_done",
    }
    return mapping.get(subject, "math_done")


# ── Progress ─────────────────────────────────────────────────────────────────

@app.get("/api/progress/{child}", response_model=ProgressResponse)
def get_progress(child: str):
    summary = ps.get_progress_summary(child)
    return ProgressResponse(**summary)


# ── Entertainment ─────────────────────────────────────────────────────────────

@app.get("/api/entertainment/status", response_model=EntertainmentStatusResponse)
def entertainment_status():
    session = ss.get_current_session()
    unlocked, minutes = ps.is_entertainment_unlocked(session)
    after_cutoff = ss.is_after_cutoff(session)

    if not unlocked:
        return EntertainmentStatusResponse(
            unlocked=False,
            minutes=None,
            music_only=after_cutoff,
            message="Hai bé cần hoàn thành bài học trước.",
        )

    if after_cutoff:
        return EntertainmentStatusResponse(
            unlocked=True,
            minutes=None,
            music_only=True,
            message="Đã qua giờ xem, chỉ nghe nhạc thôi nhé.",
        )

    return EntertainmentStatusResponse(
        unlocked=True,
        minutes=minutes,
        music_only=False,
        message=f"Hai bé có {minutes} phút giải trí!",
    )


@app.get("/api/entertainment/videos/{child}", response_model=EntertainmentVideosResponse)
def entertainment_videos(child: str):
    session = ss.get_current_session()
    after_cutoff = ss.is_after_cutoff(session)

    if after_cutoff:
        videos = es.get_music_playlist()
        playlist_type = "music"
    else:
        videos = es.get_entertainment_playlist(child)
        playlist_type = "entertainment"

    return EntertainmentVideosResponse(
        child=child,
        playlist_type=playlist_type,
        videos=videos,
    )


@app.get("/api/entertainment/music", response_model=EntertainmentVideosResponse)
def entertainment_music():
    videos = es.get_music_playlist()
    return EntertainmentVideosResponse(
        child="chung",
        playlist_type="music",
        videos=videos,
    )


@app.get("/api/entertainment/random-videos/{child}", response_model=RandomVideosResponse)
def entertainment_random_videos(child: str, count: int = 12):
    raw = es.get_random_videos(child, count)
    items = []
    for v in raw:
        # Build embed src: prefer embed_playlist_url, fallback to playlist_id, then direct_video_url
        embed_src = (
            v.get("embed_playlist_url", "")
            or (f"https://www.youtube.com/embed/videoseries?list={v['playlist_id']}&autoplay=1"
                if v.get("playlist_id") else "")
            or (f"https://www.youtube.com/embed/{_extract_video_id_simple(v.get('direct_video_url',''))}?autoplay=1"
                if v.get("direct_video_url") else "")
        )
        title = (
            v.get("actual_playlist_title", "")
            or v.get("verified_video_title", "")
            or v.get("requested_label", "")
            or v.get("topic_name", "Video")
        )
        items.append(RandomVideoItem(
            item_id=v.get("item_id", v.get("topic_id", "")),
            title=title,
            thumbnail_id=v.get("source_entry_video_id") or None,
            embed_src=embed_src,
            playlist=v.get("_playlist", ""),
        ))
    return RandomVideosResponse(child=child, videos=items)


def _extract_video_id_simple(url: str) -> str:
    if not url:
        return ""
    if "v=" in url:
        return url.split("v=")[-1].split("&")[0]
    if "youtu.be/" in url:
        return url.split("youtu.be/")[-1].split("?")[0]
    return ""
