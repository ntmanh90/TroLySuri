from app.logger import get_logger
from youtubesearchpython import VideosSearch

log = get_logger()


def search_youtube(query: str) -> str | None:
    try:
        log.info(f"   -> YoutubeSearchPython tìm kiếm: \"{query}\"")
        search = VideosSearch(query, limit=1)
        results = search.result()

        items = results.get("result", [])
        if items:
            video = items[0]
            video_id = video.get("id")
            title = video.get("title", "?")
            log.info(f"   -> Tìm được: [{title}] id={video_id}")
            return video_id

    except Exception as e:
        log.error(f"   -> YoutubeSearchPython lỗi: {e}")

    return None
