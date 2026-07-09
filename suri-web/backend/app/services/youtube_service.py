import json
import urllib.parse
import urllib.request

from app.logger import get_logger
from youtubesearchpython import VideosSearch

log = get_logger()


def extract_playlist_id(url: str) -> str | None:
    """Tách id playlist (list=...) từ link YouTube."""
    if not url or "list=" not in url:
        return None
    return url.split("list=")[-1].split("&")[0].split("#")[0]


def is_playlist_url(url: str) -> bool:
    """Có tham số list= là coi như playlist (kể cả link watch?v=...&list=...)."""
    return extract_playlist_id(url) is not None


def _balanced_json(s: str, start: int):
    """Trích object JSON cân bằng ngoặc bắt đầu tại vị trí '{' (tôn trọng chuỗi)."""
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(s)):
        c = s[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(s[start:i + 1])
                    except Exception:
                        return None
    return None


def _extract_yt_initial_data(html: str):
    for marker in ("var ytInitialData = ", "ytInitialData = "):
        i = html.find(marker)
        if i != -1:
            return _balanced_json(html, i + len(marker))
    return None


def _iter_renderers(node, key):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == key and isinstance(v, dict):
                yield v
            else:
                yield from _iter_renderers(v, key)
    elif isinstance(node, list):
        for it in node:
            yield from _iter_renderers(it, key)


def _renderer_title(r: dict) -> str:
    t = r.get("title", {}) or {}
    runs = t.get("runs")
    if runs:
        return (runs[0].get("text") or "").strip()
    return (t.get("simpleText") or "").strip()


def _lockup_title(lv: dict) -> str:
    t = ((lv.get("metadata") or {}).get("lockupMetadataViewModel") or {}).get("title") or {}
    if isinstance(t, dict):
        if t.get("content"):
            return t["content"].strip()
        runs = t.get("runs")
        if runs:
            return (runs[0].get("text") or "").strip()
    return ""


def fetch_playlist_videos(url: str) -> list[dict]:
    """Lấy video trong playlist qua ytInitialData (urllib, không cần API key).

    → [{youtube_id, url, title}]. Lưu ý: lấy theo trang đầu (tối đa ~100 video).
    Lỗi → trả [].
    """
    pid = extract_playlist_id(url)
    if not pid:
        return []
    page = f"https://www.youtube.com/playlist?list={pid}&hl=vi"
    try:
        req = urllib.request.Request(page, headers={
            "User-Agent": "Mozilla/5.0", "Accept-Language": "vi,en;q=0.9",
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", "ignore")
    except Exception as e:
        log.error(f"   -> Playlist tải trang lỗi cho {pid}: {e}")
        return []

    data = _extract_yt_initial_data(html)
    if not data:
        log.warning(f"   -> Playlist: không đọc được ytInitialData ({pid})")
        return []

    out, seen = [], set()

    # Layout mới: lockupViewModel (contentId + title.content)
    for lv in _iter_renderers(data, "lockupViewModel"):
        if lv.get("contentType") != "LOCKUP_CONTENT_TYPE_VIDEO":
            continue
        vid = lv.get("contentId")
        if not vid or vid in seen:
            continue
        seen.add(vid)
        out.append({
            "youtube_id": vid,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "title": _lockup_title(lv),
        })

    # Fallback layout cũ: playlistVideoRenderer
    if not out:
        for r in _iter_renderers(data, "playlistVideoRenderer"):
            vid = r.get("videoId")
            if not vid or vid in seen:
                continue
            seen.add(vid)
            out.append({
                "youtube_id": vid,
                "url": f"https://www.youtube.com/watch?v={vid}",
                "title": _renderer_title(r),
            })

    log.info(f"   -> Playlist {pid}: lấy được {len(out)} video.")
    return out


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
