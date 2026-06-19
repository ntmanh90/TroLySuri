import subprocess
import json
import re
from app.logger import get_logger

log = get_logger()

QUIZ_PROMPT = """Ban la giao vien tao cau hoi trac nghiem cho tre em Viet Nam.

Hay tao {count} cau hoi trac nghiem ve chu de: "{topic_name}"
Muc tieu hoc tap: "{learning_goal}"
Lop: {grade}

Yeu cau:
- Moi cau co 4 dap an (A, B, C, D), chi 1 dap an dung.
- Goi y chi giai thich cach suy nghi, KHONG noi thang dap an.
- Ngon ngu: tieng Viet, don gian, phu hop tre lop {grade}.
- Chi tra ve JSON array, khong co markdown hay text ngoai JSON.

Dinh dang JSON:
[
  {{
    "stem": "Cau hoi day du?",
    "options": ["Dap an A", "Dap an B", "Dap an C", "Dap an D"],
    "correct_index": 0,
    "hint": "Goi y khong lo dap an"
  }}
]

Chu de nguoi dung: "{user_text}"
"""


def generate_quiz(
    topic_name: str,
    learning_goal: str,
    grade: int,
    count: int,
) -> list[dict]:
    prompt = QUIZ_PROMPT.format(
        topic_name=topic_name,
        learning_goal=learning_goal,
        grade=grade,
        count=count,
        user_text=topic_name,
    )

    try:
        log.info(f"Generating {count} quiz questions for topic: {topic_name}")
        result = subprocess.run(
            ["claude", "-p", prompt, "--model", "claude-haiku-4-5-20251001"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=45,
        )

        output = result.stdout.strip()
        log.info(f"Claude quiz output length: {len(output)} chars")

        json_match = re.search(r'\[[\s\S]*\]', output)
        if json_match:
            questions = json.loads(json_match.group())
            log.info(f"Parsed {len(questions)} questions OK")
            return questions

        log.warning("No JSON array found in Claude quiz output")
        return []

    except subprocess.TimeoutExpired:
        log.error("Claude quiz generation timeout")
        return []
    except json.JSONDecodeError as e:
        log.error(f"Quiz JSON parse error: {e}")
        return []
    except Exception as e:
        log.error(f"Quiz generation error: {e}")
        return []


def score_answers(questions: list[dict], answers: list[int]) -> dict:
    """
    answers: list of chosen option indices (0-3), one per question.
    Returns first-attempt correct count (correct on first try, not after hint re-selection).
    """
    correct = sum(
        1 for q, a in zip(questions, answers)
        if a == q.get("correct_index")
    )
    return {
        "total": len(questions),
        "correct": correct,
    }
