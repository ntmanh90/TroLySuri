"""Kho nghe nhạc do bố/mẹ tự tạo: chủ đề (tên + ảnh) → danh sách bài hát YouTube.

Tách riêng với kho giải trí video (file riêng data/music_topics.json) nhưng dùng
chung toàn bộ logic CRUD ở `topic_store`. API y hệt entertainment_topics_service để
main.py mirror được các route /api/music/*.
"""
from pathlib import Path

from app.services import topic_store as store

DATA_DIR = Path(__file__).parent.parent.parent / "data"
MUSIC_FILE = DATA_DIR / "music_topics.json"

SHARED = store.SHARED
BUCKETS = store.BUCKETS


def get_topics(child: str | None = None) -> list[dict]:
    return store.get_topics(MUSIC_FILE)


def get_topic(child: str | None, topic_id: str) -> dict | None:
    return store.get_topic(MUSIC_FILE, topic_id)


def get_topics_for_child(child: str | None = None) -> list[dict]:
    return store.get_topics(MUSIC_FILE)


def get_topic_for_child(child: str | None, topic_id: str) -> dict | None:
    return store.get_topic(MUSIC_FILE, topic_id)


def add_topic(child: str | None, name: str, image: str = "") -> dict:
    return store.add_topic(MUSIC_FILE, name, image)


def delete_topic(child: str | None, topic_id: str) -> bool:
    return store.delete_topic(MUSIC_FILE, topic_id)


def add_video(child: str | None, topic_id: str, url: str, title: str, youtube_id: str) -> dict | None:
    return store.add_video(MUSIC_FILE, topic_id, url, title, youtube_id)


def delete_video(child: str | None, topic_id: str, video_id: str) -> bool:
    return store.delete_video(MUSIC_FILE, topic_id, video_id)


def record_view(child: str | None, topic_id: str, video_id: str) -> int | None:
    return store.record_view(MUSIC_FILE, topic_id, video_id)
