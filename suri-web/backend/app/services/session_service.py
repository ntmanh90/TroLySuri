from datetime import datetime


SESSIONS = {
    "morning":   {"cutoff": 11, "subjects": ["toan", "ky_nang"], "label": "Buoi sang"},
    "afternoon": {"cutoff": 18, "subjects": ["tieng_viet"],       "label": "Buoi chieu"},
    "evening":   {"cutoff": 22, "subjects": ["tieng_anh"],        "label": "Buoi toi"},
}

SUBJECT_LABELS = {
    "toan":       "Toan",
    "tieng_viet": "Tieng Viet",
    "tieng_anh":  "Tieng Anh",
    "ky_nang":    "Ky nang giao tiep",
}

CHILD_CONFIG = {
    "khoi": {"grade": 1, "label": "Tuan Khoi", "question_count": 5,  "session_pass": 3, "topic_pass": 4},
    "khoa": {"grade": 2, "label": "Tuan Khoa", "question_count": 10, "session_pass": 6, "topic_pass": 8},
    "chung": {"grade": 0, "label": "Hai ban",  "question_count": 3,  "session_pass": 2, "topic_pass": 2},
}


def get_current_session() -> str:
    hour = datetime.now().hour
    if hour < 11:
        return "morning"
    if hour < 18:
        return "afternoon"
    if hour < 22:
        return "evening"
    return "evening"  # sau 22h van la buoi toi


def is_after_cutoff(session: str) -> bool:
    hour = datetime.now().hour
    cutoff = SESSIONS[session]["cutoff"]
    return hour >= cutoff


def get_session_subjects(session: str) -> list[str]:
    return SESSIONS[session]["subjects"]


def get_session_subject_key(session: str) -> str:
    """Return the progress key for the main subject of this session."""
    mapping = {
        "morning": "math_done",
        "afternoon": "viet_done",
        "evening": "english_done",
    }
    return mapping[session]


def get_child_config(child: str) -> dict:
    return CHILD_CONFIG.get(child, CHILD_CONFIG["khoi"])
