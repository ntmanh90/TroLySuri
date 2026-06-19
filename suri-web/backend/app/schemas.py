from pydantic import BaseModel
from typing import Optional


# ── Original voice Q&A ──────────────────────────────────────────────────────

class AskRequest(BaseModel):
    text: str


class AskResponse(BaseModel):
    type: str  # "answer" | "youtube" | "error"
    text: str
    query: Optional[str] = None
    videoId: Optional[str] = None


# ── Session / Dashboard ──────────────────────────────────────────────────────

class ChildStatus(BaseModel):
    child: str
    label: str
    grade: int
    subjects_done: dict[str, bool]
    topic_indices: dict[str, int]


class SessionStatusResponse(BaseModel):
    session: str            # "morning" | "afternoon" | "evening"
    session_label: str
    subjects: list[str]
    is_after_cutoff: bool
    khoi: ChildStatus
    khoa: ChildStatus
    entertainment_unlocked: bool
    entertainment_minutes: Optional[int] = None


# ── Lesson / Video ───────────────────────────────────────────────────────────

class TopicVideoResponse(BaseModel):
    child: str
    subject: str
    topic_id: str
    topic_name: str
    learning_goal: str
    video_url: Optional[str] = None
    video_id: Optional[str] = None
    embed_url: Optional[str] = None
    index: int
    total: int


class LessonWatchedRequest(BaseModel):
    child: str
    subject: str
    topic_id: str


class LessonWatchedResponse(BaseModel):
    ok: bool
    message: str
    topic_advanced: bool = False
    entertainment_unlocked: bool = False
    entertainment_minutes: Optional[int] = None


# ── Quiz ─────────────────────────────────────────────────────────────────────

class QuizGenerateRequest(BaseModel):
    child: str
    subject: str
    topic_id: str


class QuizQuestion(BaseModel):
    stem: str
    options: list[str]
    correct_index: int
    hint: str


class QuizGenerateResponse(BaseModel):
    child: str
    subject: str
    topic_id: str
    topic_name: str
    questions: list[QuizQuestion]


class QuizSubmitRequest(BaseModel):
    child: str
    subject: str
    topic_id: str
    first_attempt_answers: list[int]    # chosen index on first attempt, per question


class QuizSubmitResponse(BaseModel):
    child: str
    correct: int
    total: int
    passed_session: bool
    passed_topic: bool
    session_key: str
    subject_key: str
    entertainment_unlocked: bool
    entertainment_minutes: Optional[int] = None


# ── Progress ─────────────────────────────────────────────────────────────────

class ProgressResponse(BaseModel):
    child: str
    topic_indices: dict[str, int]
    total_sessions: int
    sessions_passed: int
    topics_passed: int


# ── Entertainment ─────────────────────────────────────────────────────────────

class VideoItem(BaseModel):
    video_id: Optional[str] = None
    title: Optional[str] = None
    url: Optional[str] = None


class EntertainmentStatusResponse(BaseModel):
    unlocked: bool
    minutes: Optional[int] = None
    music_only: bool           # True when after session cutoff
    message: str


class EntertainmentVideosResponse(BaseModel):
    child: str
    playlist_type: str         # "entertainment" | "music"
    videos: list[dict]


class RandomVideoItem(BaseModel):
    item_id: str
    title: str
    thumbnail_id: Optional[str] = None     # source_entry_video_id → YouTube thumbnail
    embed_src: str                          # embed_playlist_url or video embed URL
    playlist: str


class RandomVideosResponse(BaseModel):
    child: str
    videos: list[RandomVideoItem]
