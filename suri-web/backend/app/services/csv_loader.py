import csv
import os
from pathlib import Path
from app.logger import get_logger

log = get_logger()

DATA_DIR = Path(__file__).parent.parent.parent / "data" / "csv"

# Mapping: (child, subject) -> filename
LEARNING_FILES = {
    ("khoi", "toan"):       "tuan-khoi-toan-1-day-du.csv",
    ("khoi", "tieng_viet"): "tuan-khoi-tieng-viet-1-day-du.csv",
    ("khoi", "tieng_anh"):  "tuan-khoi-tieng-anh-1-day-du.csv",
    ("khoa", "toan"):       "tuan-khoa-toan-2-day-du.csv",
    ("khoa", "tieng_viet"): "tuan-khoa-tieng-viet-2-day-du.csv",
    ("khoa", "tieng_anh"):  "tuan-khoa-tieng-anh-2-day-du.csv",
    # ky_nang: hai bé dùng chung kho bài (file nguồn) nhưng con trỏ tiến độ riêng
    ("khoi", "ky_nang"):    "ky-nang-giao-tiep-chung-raw-179.csv",
    ("khoa", "ky_nang"):    "ky-nang-giao-tiep-chung-raw-179.csv",
}

ENTERTAINMENT_FILES = {
    ("khoi", "wolfoo"):     "tuan-khoi-vlad-niki-link-hien-tai-wolfoo.csv",
    ("khoi", "lego"):       "tuan-khoi-lego-may-bay.csv",
    ("khoa", "boonie"):     "tuan-khoa-gau-boonie.csv",
    ("khoa", "doraemon"):   "tuan-khoa-doraemon.csv",
    ("chung", "ca_nhac"):   "ca-nhac-dung-chung.csv",
}

# In-memory stores
_learning: dict[tuple, list[dict]] = {}
_entertainment: dict[tuple, list[dict]] = {}


def _read_csv(filename: str) -> list[dict]:
    path = DATA_DIR / filename
    if not path.exists():
        log.warning(f"CSV not found: {path}")
        return []
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append({k.strip(): v.strip() for k, v in row.items()})
    return rows


def load_all():
    global _learning, _entertainment

    for key, filename in LEARNING_FILES.items():
        rows = _read_csv(filename)
        if key[1] == "ky_nang":
            # ky_nang là playlist items, tất cả có video URL hợp lệ dù status='planned'
            topics = [r for r in rows if r.get("playlist_id", "") or r.get("playlist_url", "")]
        else:
            # Học thuật: lesson_type full/reading + metadata_status bắt đầu bằng 'verified'
            topics = [
                r for r in rows
                if r.get("lesson_type", "") in ("full_lesson", "reading_lesson")
                and r.get("metadata_status", "").startswith("verified")
            ]
        _learning[key] = topics
        log.info(f"Loaded {len(topics)} topics for {key[0]}/{key[1]}")

    for key, filename in ENTERTAINMENT_FILES.items():
        rows = _read_csv(filename)
        active = [r for r in rows if r.get("enabled", "").lower() in ("true", "1", "yes", "")]
        _entertainment[key] = rows  # dung tat ca
        log.info(f"Loaded {len(rows)} entertainment videos for {key[0]}/{key[1]}")


def get_topics(child: str, subject: str) -> list[dict]:
    return _learning.get((child, subject), [])


def get_topic_by_id(child: str, subject: str, topic_id: str) -> dict | None:
    for t in get_topics(child, subject):
        if t.get("topic_id") == topic_id:
            return t
    return None


def get_topic_at_index(child: str, subject: str, index: int) -> dict | None:
    topics = get_topics(child, subject)
    if 0 <= index < len(topics):
        return topics[index]
    return None


def get_entertainment_videos(child: str, playlist: str) -> list[dict]:
    return _entertainment.get((child, playlist), [])


def get_music_videos() -> list[dict]:
    return _entertainment.get(("chung", "ca_nhac"), [])
