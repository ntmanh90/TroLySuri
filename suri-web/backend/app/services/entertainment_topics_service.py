"""Kho giải trí do bố/mẹ tự tạo: chủ đề (tên + ảnh) → danh sách video YouTube.

Per-bé (khoi/khoa). Lưu toàn bộ ở data/entertainment_topics.json theo kiểu
read-modify-write cả file (giống reminder_service / progress_service). Số thứ tự
của chủ đề & video suy ra từ vị trí trong mảng khi trả ra (không lưu).
"""
import json
import secrets
from pathlib import Path

from app.logger import get_logger

log = get_logger()

DATA_DIR = Path(__file__).parent.parent.parent / "data"
TOPICS_FILE = DATA_DIR / "entertainment_topics.json"

CHILDREN = ["khoi", "khoa"]
SHARED = "all"                       # kho dùng chung cho cả hai bé
BUCKETS = [SHARED, "khoi", "khoa"]   # các "ngăn" lưu trong file


def _thumbnail(youtube_id: str) -> str:
    return f"https://img.youtube.com/vi/{youtube_id}/mqdefault.jpg" if youtube_id else ""


def _load() -> dict:
    if not TOPICS_FILE.exists():
        return {b: [] for b in BUCKETS}
    try:
        with open(TOPICS_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        log.error(f"Error loading entertainment_topics.json: {e}")
        return {b: [] for b in BUCKETS}
    for b in BUCKETS:
        data.setdefault(b, [])
    return data


def _save(data: dict):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(TOPICS_FILE, "w", encoding="utf-8") as f:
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
    }


def _topic_out(t: dict, number: int) -> dict:
    videos = t.get("videos", [])
    return {
        "id": t.get("id", ""),
        "number": number,
        "name": t.get("name", ""),
        "image": t.get("image", ""),
        "video_count": len(videos),
        "videos": [_video_out(v, i + 1) for i, v in enumerate(videos)],
    }


def get_topics(child: str) -> list[dict]:
    data = _load()
    return [_topic_out(t, i + 1) for i, t in enumerate(data.get(child, []))]


def _find_topic_raw(data: dict, child: str, topic_id: str) -> dict | None:
    for t in data.get(child, []):
        if t.get("id") == topic_id:
            return t
    return None


def get_topic(child: str, topic_id: str) -> dict | None:
    """Một chủ đề kèm số thứ tự (1-based) đúng vị trí trong một ngăn (bucket)."""
    data = _load()
    for i, t in enumerate(data.get(child, [])):
        if t.get("id") == topic_id:
            return _topic_out(t, i + 1)
    return None


# ── Góc nhìn của BÉ: gộp kho chung ("all") + kho riêng, đánh số liền mạch ──────

def get_topics_for_child(child: str) -> list[dict]:
    data = _load()
    items = data.get(SHARED, []) + data.get(child, [])
    return [_topic_out(t, i + 1) for i, t in enumerate(items)]


def get_topic_for_child(child: str, topic_id: str) -> dict | None:
    for t in get_topics_for_child(child):
        if t["id"] == topic_id:
            return t
    return None


def add_topic(child: str, name: str, image: str = "") -> dict:
    data = _load()
    topic = {"id": _new_id("t"), "name": (name or "").strip(), "image": image, "videos": []}
    data.setdefault(child, []).append(topic)
    _save(data)
    return _topic_out(topic, len(data[child]))


def delete_topic(child: str, topic_id: str) -> bool:
    data = _load()
    topics = data.get(child, [])
    new = [t for t in topics if t.get("id") != topic_id]
    if len(new) == len(topics):
        return False
    data[child] = new
    _save(data)
    return True


def add_video(child: str, topic_id: str, url: str, title: str, youtube_id: str) -> dict | None:
    data = _load()
    topic = _find_topic_raw(data, child, topic_id)
    if topic is None:
        return None
    video = {"id": _new_id("v"), "youtube_id": youtube_id, "url": url, "title": (title or "").strip()}
    topic.setdefault("videos", []).append(video)
    _save(data)
    return _video_out(video, len(topic["videos"]))


def delete_video(child: str, topic_id: str, video_id: str) -> bool:
    data = _load()
    topic = _find_topic_raw(data, child, topic_id)
    if topic is None:
        return False
    videos = topic.get("videos", [])
    new = [v for v in videos if v.get("id") != video_id]
    if len(new) == len(videos):
        return False
    topic["videos"] = new
    _save(data)
    return True
