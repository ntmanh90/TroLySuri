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


# ── Dashboard ────────────────────────────────────────────────────────────────

class SubjectProgress(BaseModel):
    subject: str
    label: str
    planned_number: int      # số bài hôm nay (1-based)
    completed_number: int    # số bài đã hoàn thành (0 = chưa)
    total: int


class SessionStatus(BaseModel):
    session: str                 # morning | afternoon | evening
    session_label: str           # Buổi sáng | Buổi chiều | Buổi tối
    is_current: bool             # có phải buổi đang diễn ra theo giờ không
    started: bool                # đã bấm Bắt đầu chưa (started_at != null)
    done: bool                   # step_index >= tổng số bước
    step_index: int
    total_steps: int
    current_step_label: str      # tên bước đang làm, vd "Học Toán" ("" nếu đã xong)
    status_label: str            # "Chưa bắt đầu" | "Đang học · Học Toán (2/4)" | "Đã xong"
    steps: list[dict]            # [{type, subject?, label}] — label là tên bước


class DashboardChild(BaseModel):
    child: str
    label: str
    grade: int
    avatar: str = ""
    session: str
    session_label: str
    step_index: int
    current_step_label: str
    started: bool
    entertainment_unlocked: bool
    subjects: list[SubjectProgress]
    sessions: list[SessionStatus]


class ReminderLogEntry(BaseModel):
    time: str
    child: str
    child_label: str
    session: str
    case: str
    case_label: str
    count: Optional[int] = None
    message: str


class DashboardResponse(BaseModel):
    session: str
    session_label: str
    is_after_cutoff: bool
    children: list[DashboardChild]
    reminder_log: list[ReminderLogEntry] = []


# ── Step engine ──────────────────────────────────────────────────────────────

class StepCurrentResponse(BaseModel):
    child: str
    session: str
    session_label: str
    step_index: int
    total_steps: int
    type: str                       # lesson | homework | entertainment | reading | done
    label: Optional[str] = None
    subject: Optional[str] = None
    subject_label: Optional[str] = None
    minutes: Optional[int] = None
    min_minutes: Optional[int] = None
    prompt: Optional[str] = None
    video: Optional[dict] = None     # với type=lesson
    exercises: Optional[list] = None # với type=exercise (bài tập của bài hôm nay)
    started_at: Optional[str] = None # với type=entertainment (mốc bắt đầu đếm giờ)
    entertainment_unlocked: bool = False
    all_done: bool = False
    is_first_lesson: bool = False    # bước học đầu của phiên (để đánh dấu started)


class ChildActionRequest(BaseModel):
    child: str


class StepActionResponse(BaseModel):
    ok: bool
    step_index: int
    entertainment_unlocked: bool = False
    all_done: bool = False


# ── Lessons / lesson plan ────────────────────────────────────────────────────

class LessonListItem(BaseModel):
    number: int                      # 1-based
    topic_id: str
    topic_name: str
    learning_goal: str = ""
    completed: bool = False
    is_today: bool = False


class LessonListResponse(BaseModel):
    child: str
    subject: str
    subject_label: str
    planned_number: int
    completed_number: int
    total: int
    items: list[LessonListItem]


class LessonPlanRequest(BaseModel):
    child: str
    subject: str
    number: int                      # 1-based số bài bố đặt cho hôm nay


# ── Reminders ────────────────────────────────────────────────────────────────
# Cấu hình nhắc nay nằm trong schedule (xem /api/schedule); không còn RemindersConfig.

class RemindAckRequest(BaseModel):
    child: str
    session: str
    case: str


# ── Entertainment ─────────────────────────────────────────────────────────────

class EntertainmentStatusResponse(BaseModel):
    unlocked: bool
    minutes: Optional[int] = None
    music_only: bool
    started_at: Optional[str] = None
    message: str


class EntertainmentVideosResponse(BaseModel):
    child: str
    playlist_type: str         # "entertainment" | "music"
    videos: list[dict]


class RandomVideoItem(BaseModel):
    item_id: str
    title: str
    thumbnail_id: Optional[str] = None
    embed_src: str
    playlist: str


class RandomVideosResponse(BaseModel):
    child: str
    videos: list[RandomVideoItem]


# ── Entertainment topics (kho do bố/mẹ tạo) ───────────────────────────────────

class EntVideo(BaseModel):
    id: str
    number: int
    youtube_id: str
    url: str
    title: str
    thumbnail: str
    views: int = 0


class EntTopic(BaseModel):
    id: str
    number: int
    name: str
    image: str = ""
    video_count: int
    total_views: int = 0
    videos: list[EntVideo]


class EntTopicsResponse(BaseModel):
    child: str
    topics: list[EntTopic]


class AddVideoRequest(BaseModel):
    url: str


class VoiceSelectRequest(BaseModel):
    child: str
    level: str                       # "topics" | "videos"
    topic_id: Optional[str] = None   # bắt buộc khi level="videos"
    text: str


class VoiceSelectResponse(BaseModel):
    action: str                      # "select" | "back" | "unknown"
    number: Optional[int] = None
    target_id: Optional[str] = None
    target_name: Optional[str] = None
    text: str


# ── Hồ sơ người học ───────────────────────────────────────────────────────────

class LearnerProfile(BaseModel):
    name: str = "bé"          # tên gọi ngắn (cho giọng nói {ten})
    full_name: str = "Bé"     # họ tên đầy đủ (hiển thị)
    avatar: str = ""          # URL ảnh đại diện (/api/uploads/...)
    grade: int = 1


# ── Môn học / bài giảng / bài tập (admin tự tạo) ──────────────────────────────

class Exercise(BaseModel):
    id: str
    number: int
    title: str = ""
    content: str = ""
    image: str = ""


class LessonItem(BaseModel):
    id: str
    number: int
    youtube_id: str = ""
    url: str = ""
    title: str = ""
    goal: str = ""
    thumbnail: str = ""
    exercise_count: int = 0
    exercises: list[Exercise] = []


class Subject(BaseModel):
    id: str
    number: int
    name: str
    icon: str = "📚"
    lesson_count: int = 0
    lessons: list[LessonItem] = []


class SubjectsResponse(BaseModel):
    subjects: list[Subject]


class SubjectCreateRequest(BaseModel):
    name: str
    icon: str = "📚"


class AddLessonRequest(BaseModel):
    url: str
    goal: str = ""
