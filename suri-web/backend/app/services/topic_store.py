"""Lõi dùng chung cho các kho "chủ đề → video" do bố/mẹ tự tạo.

Mỗi kho là một file JSON riêng (giải trí: entertainment_topics.json,
nghe nhạc: music_topics.json) nhưng cùng cấu trúc: một kho duy nhất (key "all")
chứa danh sách chủ đề (tên + ảnh) → danh sách video YouTube. Số thứ tự của chủ đề
& video suy ra từ vị trí trong mảng khi trả ra (không lưu). Read-modify-write cả file.

Các hàm nhận `file` (Path) làm tham số đầu để cùng logic phục vụ nhiều kho.
"""
import json
import secrets
from pathlib import Path

from app.logger import get_logger

log = get_logger()

# Một người học → chỉ còn MỘT kho duy nhất (giữ key "all" để không phải migrate file).
SHARED = "all"
BUCKETS = [SHARED]


def _thumbnail(youtube_id: str) -> str:
    return f"https://img.youtube.com/vi/{youtube_id}/mqdefault.jpg" if youtube_id else ""


def load(file: Path) -> dict:
    if not file.exists():
        return {b: [] for b in BUCKETS}
    try:
        with open(file, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        log.error(f"Error loading {file.name}: {e}")
        return {b: [] for b in BUCKETS}
    for b in BUCKETS:
        data.setdefault(b, [])
    return data


def save(file: Path, data: dict):
    file.parent.mkdir(parents=True, exist_ok=True)
    with open(file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _new_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(3)}"


def _video_out(v: dict, number: int) -> dict:
    return {
        "id": v.get("id", ""),
        "number": number,
        "youtube_id": v.get("youtube_id", ""),
        "url": v.get("url", ""),
        "title": v.get("title", ""),
        "thumbnail": _thumbnail(v.get("youtube_id", "")),
        "views": int(v.get("views", 0)),
    }


def _topic_out(t: dict, number: int) -> dict:
    videos = t.get("videos", [])
    return {
        "id": t.get("id", ""),
        "number": number,
        "name": t.get("name", ""),
        "image": t.get("image", ""),
        "video_count": len(videos),
        "total_views": sum(int(v.get("views", 0)) for v in videos),
        "videos": [_video_out(v, i + 1) for i, v in enumerate(videos)],
    }


def _find_topic_raw(data: dict, topic_id: str) -> dict | None:
    for t in data.get(SHARED, []):
        if t.get("id") == topic_id:
            return t
    return None


def get_topics(file: Path) -> list[dict]:
    data = load(file)
    return [_topic_out(t, i + 1) for i, t in enumerate(data.get(SHARED, []))]


def get_topic(file: Path, topic_id: str) -> dict | None:
    """Một chủ đề kèm số thứ tự (1-based) theo vị trí trong kho."""
    data = load(file)
    for i, t in enumerate(data.get(SHARED, [])):
        if t.get("id") == topic_id:
            return _topic_out(t, i + 1)
    return None


def add_topic(file: Path, name: str, image: str = "") -> dict:
    data = load(file)
    topic = {"id": _new_id("t"), "name": (name or "").strip(), "image": image, "videos": []}
    data.setdefault(SHARED, []).append(topic)
    save(file, data)
    return _topic_out(topic, len(data[SHARED]))


def delete_topic(file: Path, topic_id: str) -> bool:
    data = load(file)
    topics = data.get(SHARED, [])
    new = [t for t in topics if t.get("id") != topic_id]
    if len(new) == len(topics):
        return False
    data[SHARED] = new
    save(file, data)
    return True


def add_video(file: Path, topic_id: str, url: str, title: str, youtube_id: str) -> dict | None:
    data = load(file)
    topic = _find_topic_raw(data, topic_id)
    if topic is None:
        return None
    video = {"id": _new_id("v"), "youtube_id": youtube_id, "url": url, "title": (title or "").strip(), "views": 0}
    topic.setdefault("videos", []).append(video)
    save(file, data)
    return _video_out(video, len(topic["videos"]))


def record_view(file: Path, topic_id: str, video_id: str) -> int | None:
    """Tăng số lần xem của một video lên 1. Trả về tổng số lần xem mới (hoặc None nếu không tìm thấy)."""
    data = load(file)
    topic = _find_topic_raw(data, topic_id)
    if topic is None:
        return None
    for v in topic.get("videos", []):
        if v.get("id") == video_id:
            v["views"] = int(v.get("views", 0)) + 1
            save(file, data)
            return v["views"]
    return None


def delete_video(file: Path, topic_id: str, video_id: str) -> bool:
    data = load(file)
    topic = _find_topic_raw(data, topic_id)
    if topic is None:
        return False
    videos = topic.get("videos", [])
    new = [v for v in videos if v.get("id") != video_id]
    if len(new) == len(videos):
        return False
    topic["videos"] = new
    save(file, data)
    return True
