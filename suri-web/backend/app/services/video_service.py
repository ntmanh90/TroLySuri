from app.logger import get_logger
from app.services import csv_loader

log = get_logger()


def _topic_to_video_dict(topic: dict, index: int, total: int) -> dict:
    topic_id = topic.get("topic_id", "")
    topic_name = topic.get("topic_name", "")
    learning_goal = topic.get("learning_goal", "")

    # Ưu tiên: direct_video_url → playlist_video_url → playlist_url
    video_url = (
        topic.get("direct_video_url", "")
        or topic.get("playlist_video_url", "")
        or topic.get("playlist_url", "")
    )
    video_id = _extract_video_id(video_url) if video_url else None

    # Playlist embed URL (dành cho ky_nang và các playlist)
    playlist_id = topic.get("playlist_id", "")
    embed_url = None
    if playlist_id and not video_id:
        embed_url = f"https://www.youtube.com/embed/videoseries?list={playlist_id}&autoplay=1"

    return {
        "topic_id": topic_id,
        "topic_name": topic_name,
        "learning_goal": learning_goal,
        "video_url": video_url,
        "video_id": video_id,
        "embed_url": embed_url,
        "index": index,
        "total": total,
    }


def get_lesson_video(child: str, subject: str, topic_id: str) -> dict | None:
    topic = csv_loader.get_topic_by_id(child, subject, topic_id)
    if not topic:
        log.warning(f"Topic not found: {child}/{subject}/{topic_id}")
        return None
    total = len(csv_loader.get_topics(child, subject))
    index = next(
        (i for i, t in enumerate(csv_loader.get_topics(child, subject)) if t.get("topic_id") == topic_id),
        0,
    )
    return _topic_to_video_dict(topic, index, total)


def get_current_topic_video(child: str, subject: str, index: int) -> dict | None:
    topic = csv_loader.get_topic_at_index(child, subject, index)
    if not topic:
        log.warning(f"No topic at index {index} for {child}/{subject}")
        return None
    total = len(csv_loader.get_topics(child, subject))
    return _topic_to_video_dict(topic, index, total)


def _extract_video_id(url: str) -> str | None:
    if not url:
        return None
    # youtu.be/ID
    if "youtu.be/" in url:
        part = url.split("youtu.be/")[-1]
        return part.split("?")[0].split("&")[0]
    # youtube.com/watch?v=ID
    if "v=" in url:
        part = url.split("v=")[-1]
        return part.split("&")[0].split("?")[0]
    # youtube.com/embed/ID
    if "embed/" in url:
        part = url.split("embed/")[-1]
        return part.split("?")[0]
    # youtube.com/shorts/ID
    if "shorts/" in url:
        part = url.split("shorts/")[-1]
        return part.split("?")[0]
    return None
