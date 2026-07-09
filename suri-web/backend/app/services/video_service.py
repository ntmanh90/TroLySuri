"""Chuyển một bài giảng (subjects_service) tại vị trí index → dict video cho frontend,
và lấy danh sách bài tập của bài (cho bước 'exercise')."""
from app.logger import get_logger
from app.services import subjects_service as subs

log = get_logger()


def _lesson_to_video_dict(lesson: dict, index: int, total: int) -> dict:
    youtube_id = lesson.get("youtube_id", "") or None
    embed_url = f"https://www.youtube.com/embed/{youtube_id}?autoplay=1" if youtube_id else None
    return {
        "topic_id": lesson.get("id", ""),
        "topic_name": lesson.get("title", ""),
        "learning_goal": lesson.get("goal", ""),
        "video_url": lesson.get("url", ""),
        "video_id": youtube_id,
        "embed_url": embed_url,
        "index": index,
        "total": total,
    }


def get_current_topic_video(child: str, subject: str, index: int) -> dict | None:
    lessons = subs.get_lessons(subject)
    if not (0 <= index < len(lessons)):
        log.warning(f"No lesson at index {index} for subject {subject}")
        return None
    return _lesson_to_video_dict(lessons[index], index, len(lessons))


def get_lesson_exercises(subject: str, index: int) -> list[dict]:
    """Bài tập của bài hôm nay (tại index) — cho bước 'exercise'."""
    return subs.get_lesson_exercises(subject, index)
