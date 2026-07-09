"""Kho giải trí do bố/mẹ tự tạo: chủ đề (tên + ảnh) → danh sách video YouTube.

Lưu ở data/entertainment_topics.json. Toàn bộ logic CRUD nằm ở `topic_store`
(dùng chung với kho nghe nhạc); module này chỉ gắn file của giải trí + giữ nguyên
API public để main.py và frontend không phải đổi.
"""
from pathlib import Path

from app.services import topic_store as store

DATA_DIR = Path(__file__).parent.parent.parent / "data"
TOPICS_FILE = DATA_DIR / "entertainment_topics.json"

# Giữ tương thích import cũ (main.py dùng ets.BUCKETS để validate ngăn).
SHARED = store.SHARED
BUCKETS = store.BUCKETS


def get_topics(child: str | None = None) -> list[dict]:
    return store.get_topics(TOPICS_FILE)


def get_topic(child: str | None, topic_id: str) -> dict | None:
    return store.get_topic(TOPICS_FILE, topic_id)


# ── Góc nhìn của BÉ: kho duy nhất, đánh số 1-based ────────────────────────────

def get_topics_for_child(child: str | None = None) -> list[dict]:
    return store.get_topics(TOPICS_FILE)


def get_topic_for_child(child: str | None, topic_id: str) -> dict | None:
    return store.get_topic(TOPICS_FILE, topic_id)


def add_topic(child: str | None, name: str, image: str = "") -> dict:
    return store.add_topic(TOPICS_FILE, name, image)


def delete_topic(child: str | None, topic_id: str) -> bool:
    return store.delete_topic(TOPICS_FILE, topic_id)


def add_video(child: str | None, topic_id: str, url: str, title: str, youtube_id: str) -> dict | None:
    return store.add_video(TOPICS_FILE, topic_id, url, title, youtube_id)


def delete_video(child: str | None, topic_id: str, video_id: str) -> bool:
    return store.delete_video(TOPICS_FILE, topic_id, video_id)


def record_view(child: str | None, topic_id: str, video_id: str) -> int | None:
    return store.record_view(TOPICS_FILE, topic_id, video_id)
