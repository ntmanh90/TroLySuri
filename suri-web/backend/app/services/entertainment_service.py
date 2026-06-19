import random
from datetime import datetime
from app.logger import get_logger
from app.services import csv_loader
from app.services.session_service import is_after_cutoff, get_current_session

log = get_logger()

CHILD_PLAYLISTS = {
    "khoi": ["wolfoo", "lego"],
    "khoa": ["boonie", "doraemon"],
}


def get_entertainment_playlist(child: str) -> list[dict]:
    """Return available video list for a child based on current time."""
    session = get_current_session()
    if is_after_cutoff(session):
        log.info(f"After cutoff — returning music only for {child}")
        return csv_loader.get_music_videos()

    playlists = CHILD_PLAYLISTS.get(child, [])
    videos = []
    for pl in playlists:
        videos.extend(csv_loader.get_entertainment_videos(child, pl))
    log.info(f"Entertainment playlist for {child}: {len(videos)} videos")
    return videos


def get_music_playlist() -> list[dict]:
    return csv_loader.get_music_videos()


def pick_random_video(child: str) -> dict | None:
    videos = get_entertainment_playlist(child)
    if not videos:
        return None
    return random.choice(videos)


def pick_random_music() -> dict | None:
    music = get_music_videos()
    if not music:
        return None
    return random.choice(music)


def get_music_videos() -> list[dict]:
    return csv_loader.get_music_videos()


def get_random_videos(child: str, count: int = 12) -> list[dict]:
    """Return `count` videos distributed evenly across the child's playlists."""
    playlists = CHILD_PLAYLISTS.get(child, [])
    if not playlists:
        return []

    per_playlist = count // len(playlists)
    result = []
    for pl in playlists:
        videos = csv_loader.get_entertainment_videos(child, pl)
        sample_size = min(per_playlist, len(videos))
        sample = random.sample(videos, sample_size)
        # Annotate each video with its playlist name
        for v in sample:
            v = dict(v)
            v["_playlist"] = pl
            result.append(v)

    random.shuffle(result)
    selected = result[:count]
    log.info(f"Random videos for {child}: {len(selected)} items from {playlists}")
    return selected


def calc_entertainment_minutes(khoi_score: int, khoa_score: int) -> int:
    return max(10, min(15, khoi_score + khoa_score))


def is_time_gate_open() -> bool:
    """Returns True if we are still within the allowed entertainment window."""
    session = get_current_session()
    return not is_after_cutoff(session)
