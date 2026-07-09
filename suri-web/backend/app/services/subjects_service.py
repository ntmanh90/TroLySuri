"""Kho môn học do admin tự tạo: môn → bài giảng (link YouTube) → bài tập.

Lưu toàn bộ ở data/subjects.json theo kiểu read-modify-write cả file (giống
entertainment_topics_service). Số thứ tự của bài & bài tập suy ra từ vị trí trong
mảng khi trả ra (không lưu).

Cấu trúc:
[
  { "id", "name", "icon",
    "lessons": [
      { "id", "youtube_id", "url", "title", "goal",
        "exercises": [ { "id", "title", "content", "image" } ] }
    ] }
]
"""
import json
import secrets
from pathlib import Path

from app.logger import get_logger

log = get_logger()

DATA_DIR = Path(__file__).parent.parent.parent / "data"
SUBJECTS_FILE = DATA_DIR / "subjects.json"


def _thumbnail(youtube_id: str) -> str:
    return f"https://img.youtube.com/vi/{youtube_id}/mqdefault.jpg" if youtube_id else ""


def _new_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(3)}"


def _load() -> list:
    if not SUBJECTS_FILE.exists():
        return []
    try:
        with open(SUBJECTS_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        log.error(f"Error loading subjects.json: {e}")
        return []
    return data if isinstance(data, list) else []


def _save(data: list):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(SUBJECTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ── Output shaping (đánh số 1-based theo vị trí) ──────────────────────────────

def _exercise_out(e: dict, number: int) -> dict:
    return {
        "id": e.get("id", ""),
        "number": number,
        "title": e.get("title", ""),
        "content": e.get("content", ""),
        "image": e.get("image", ""),
    }


def _lesson_out(le: dict, number: int) -> dict:
    exercises = le.get("exercises", [])
    return {
        "id": le.get("id", ""),
        "number": number,
        "youtube_id": le.get("youtube_id", ""),
        "url": le.get("url", ""),
        "title": le.get("title", ""),
        "goal": le.get("goal", ""),
        "thumbnail": _thumbnail(le.get("youtube_id", "")),
        "exercise_count": len(exercises),
        "exercises": [_exercise_out(e, i + 1) for i, e in enumerate(exercises)],
    }


def _subject_out(s: dict, number: int) -> dict:
    lessons = s.get("lessons", [])
    return {
        "id": s.get("id", ""),
        "number": number,
        "name": s.get("name", ""),
        "icon": s.get("icon", "📚"),
        "lesson_count": len(lessons),
        "lessons": [_lesson_out(le, i + 1) for i, le in enumerate(lessons)],
    }


# ── Subjects ──────────────────────────────────────────────────────────────────

def get_subjects() -> list[dict]:
    return [_subject_out(s, i + 1) for i, s in enumerate(_load())]


def subject_ids() -> list[str]:
    return [s.get("id", "") for s in _load()]


def _find_subject_raw(data: list, subject_id: str) -> dict | None:
    return next((s for s in data if s.get("id") == subject_id), None)


def get_subject(subject_id: str) -> dict | None:
    data = _load()
    for i, s in enumerate(data):
        if s.get("id") == subject_id:
            return _subject_out(s, i + 1)
    return None


def get_subject_name(subject_id: str) -> str:
    s = _find_subject_raw(_load(), subject_id)
    return s.get("name", subject_id) if s else subject_id


def add_subject(name: str, icon: str = "📚") -> dict:
    data = _load()
    subject = {"id": _new_id("sub"), "name": (name or "").strip(), "icon": icon or "📚", "lessons": []}
    data.append(subject)
    _save(data)
    return _subject_out(subject, len(data))


def update_subject(subject_id: str, name: str | None = None, icon: str | None = None) -> dict | None:
    data = _load()
    s = _find_subject_raw(data, subject_id)
    if s is None:
        return None
    if name is not None:
        s["name"] = name.strip()
    if icon is not None:
        s["icon"] = icon
    _save(data)
    return get_subject(subject_id)


def delete_subject(subject_id: str) -> bool:
    data = _load()
    new = [s for s in data if s.get("id") != subject_id]
    if len(new) == len(data):
        return False
    _save(new)
    return True


# ── Lessons ───────────────────────────────────────────────────────────────────

def add_lesson(subject_id: str, url: str, title: str, youtube_id: str, goal: str = "") -> dict | None:
    data = _load()
    s = _find_subject_raw(data, subject_id)
    if s is None:
        return None
    lesson = {
        "id": _new_id("les"), "youtube_id": youtube_id, "url": url,
        "title": (title or "").strip(), "goal": (goal or "").strip(), "exercises": [],
    }
    s.setdefault("lessons", []).append(lesson)
    _save(data)
    return _lesson_out(lesson, len(s["lessons"]))


def add_lessons(subject_id: str, items: list[dict], goal: str = "") -> list[dict] | None:
    """Thêm nhiều bài giảng một lần (vd toàn bộ video của một playlist).

    items: [{youtube_id, url, title}]. Trả danh sách bài đã thêm (đánh số mới).
    """
    data = _load()
    s = _find_subject_raw(data, subject_id)
    if s is None:
        return None
    lessons = s.setdefault("lessons", [])
    base = len(lessons)
    added = []
    for it in items:
        lesson = {
            "id": _new_id("les"),
            "youtube_id": it.get("youtube_id", ""),
            "url": it.get("url", ""),
            "title": (it.get("title") or "").strip(),
            "goal": (goal or "").strip(),
            "exercises": [],
        }
        lessons.append(lesson)
        added.append(lesson)
    _save(data)
    return [_lesson_out(le, base + i + 1) for i, le in enumerate(added)]


def delete_lesson(subject_id: str, lesson_id: str) -> bool:
    data = _load()
    s = _find_subject_raw(data, subject_id)
    if s is None:
        return False
    lessons = s.get("lessons", [])
    new = [le for le in lessons if le.get("id") != lesson_id]
    if len(new) == len(lessons):
        return False
    s["lessons"] = new
    _save(data)
    return True


def get_lessons(subject_id: str) -> list[dict]:
    s = get_subject(subject_id)
    return s["lessons"] if s else []


def get_lesson_at(subject_id: str, index: int) -> dict | None:
    """Bài tại vị trí index (0-based) — dùng cho bước lesson theo tiến độ."""
    lessons = get_lessons(subject_id)
    if 0 <= index < len(lessons):
        return lessons[index]
    return None


# ── Exercises (bài tập của một bài giảng) ─────────────────────────────────────

def _find_lesson_raw(data: list, subject_id: str, lesson_id: str) -> dict | None:
    s = _find_subject_raw(data, subject_id)
    if s is None:
        return None
    return next((le for le in s.get("lessons", []) if le.get("id") == lesson_id), None)


def add_exercise(subject_id: str, lesson_id: str, title: str, content: str, image: str = "") -> dict | None:
    data = _load()
    le = _find_lesson_raw(data, subject_id, lesson_id)
    if le is None:
        return None
    ex = {"id": _new_id("ex"), "title": (title or "").strip(), "content": (content or "").strip(), "image": image}
    le.setdefault("exercises", []).append(ex)
    _save(data)
    return _exercise_out(ex, len(le["exercises"]))


def update_exercise(subject_id: str, lesson_id: str, exercise_id: str,
                    title: str | None = None, content: str | None = None, image: str | None = None) -> dict | None:
    data = _load()
    le = _find_lesson_raw(data, subject_id, lesson_id)
    if le is None:
        return None
    ex = next((e for e in le.get("exercises", []) if e.get("id") == exercise_id), None)
    if ex is None:
        return None
    if title is not None:
        ex["title"] = title.strip()
    if content is not None:
        ex["content"] = content.strip()
    if image is not None:
        ex["image"] = image
    _save(data)
    idx = le["exercises"].index(ex)
    return _exercise_out(ex, idx + 1)


def delete_exercise(subject_id: str, lesson_id: str, exercise_id: str) -> bool:
    data = _load()
    le = _find_lesson_raw(data, subject_id, lesson_id)
    if le is None:
        return False
    exercises = le.get("exercises", [])
    new = [e for e in exercises if e.get("id") != exercise_id]
    if len(new) == len(exercises):
        return False
    le["exercises"] = new
    _save(data)
    return True


def get_lesson_exercises(subject_id: str, index: int) -> list[dict]:
    """Bài tập của bài tại vị trí index (0-based) — cho bước 'exercise'."""
    le = get_lesson_at(subject_id, index)
    if not le:
        return []
    return [_exercise_out(e, i + 1) for i, e in enumerate(le.get("exercises", []))]
