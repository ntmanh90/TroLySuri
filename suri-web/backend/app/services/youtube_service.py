import json
import urllib.parse
import urllib.request

from app.logger import get_logger
from youtubesearchpython import VideosSearch

log = get_logger()


def extract_video_id(url: str) -> str | None:
    """Tách video id từ mọi dạng link YouTube (watch / youtu.be / embed / shorts)."""
    if not url:
        return None
    if "youtu.be/" in url:
        return url.split("youtu.be/")[-1].split("?")[0].split("&")[0]
    if "v=" in url:
        return url.split("v=")[-1].split("&")[0].split("?")[0]
    if "embed/" in url:
        return url.split("embed/")[-1].split("?")[0]
    if "shorts/" in url:
        return url.split("shorts/")[-1].split("?")[0]
    return None


def fetch_video_meta(url: str) -> dict:
    """Lấy {youtube_id, title, thumbnail} từ link YouTube qua oEmbed (không cần API key).

    Luôn trả dict; nếu oEmbed lỗi thì title="" nhưng vẫn giữ id + thumbnail.
    """
    youtube_id = extract_video_id(url) or ""
    thumbnail = f"https://img.youtube.com/vi/{youtube_id}/mqdefault.jpg" if youtube_id else ""
    title = ""
    try:
        watch_url = f"https://www.youtube.com/watch?v={youtube_id}" if youtube_id else url
        oembed = "https://www.youtube.com/oembed?" + urllib.parse.urlencode(
            {"url": watch_url, "format": "json"}
        )
        req = urllib.request.Request(oembed, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        title = (data.get("title") or "").strip()
        log.info(f"   -> oEmbed OK: [{title}] id={youtube_id}")
    except Exception as e:
        log.warning(f"   -> oEmbed lỗi cho {url}: {e}")
    return {"youtube_id": youtube_id, "title": title, "thumbnail": thumbnail}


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
