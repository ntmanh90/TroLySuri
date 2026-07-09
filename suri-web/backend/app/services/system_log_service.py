"""Nhật ký hệ thống — CHỈ ngày hiện tại (sang ngày mới tự xoá, không lưu quá khứ).

Ghi `data/system_log.json`. Dùng để theo dõi hệ thống có chạy ổn định không:
khởi động/tắt, lỗi (error/warning tự bắt từ logger "suri"), và nhịp tim định kỳ
cho biết tác vụ nền còn sống. Hiển thị ở tab "Hệ thống" trong trang Admin.

QUAN TRỌNG: module này KHÔNG dùng `app.logger`/`get_logger()`. Vì handler của logger
sẽ gọi `record()` ở đây, nếu ở đây lại gọi `log.*` khi gặp lỗi sẽ tạo vòng lặp vô hạn
(error → record → save lỗi → log.error → handler → record → ...). Mọi lỗi nội bộ chỉ in
thẳng ra `sys.__stderr__`.
"""
import json
import sys
from datetime import date, datetime
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent.parent / "data"
LOG_FILE = DATA_DIR / "system_log.json"

MAX_ENTRIES = 500  # giữ file không phình trong ngày bận; cắt bớt dòng cũ nhất

LEVEL_LABEL = {
    "info": "Thông tin",
    "warning": "Cảnh báo",
    "error": "Lỗi",
}


def _today() -> str:
    return date.today().isoformat()


def _empty() -> dict:
    return {"date": _today(), "counts": {"info": 0, "warning": 0, "error": 0}, "entries": []}


def _load() -> dict:
    today = _today()
    if not LOG_FILE.exists():
        return _empty()
    try:
        with open(LOG_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"[system_log] Error loading system_log.json: {e}", file=sys.__stderr__)
        return _empty()
    # Sang ngày mới → reset, không giữ quá khứ
    if data.get("date") != today:
        return _empty()
    data.setdefault("counts", {"info": 0, "warning": 0, "error": 0})
    data.setdefault("entries", [])
    return data


def _save(data: dict):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        # Không gọi log.* ở đây — tránh vòng lặp vô hạn với handler của logger.
        print(f"[system_log] Error saving system_log.json: {e}", file=sys.__stderr__)


def record(level: str, source: str, message: str):
    """Ghi một sự kiện hệ thống. level ∈ {info, warning, error}."""
    if level not in ("info", "warning", "error"):
        level = "info"
    data = _load()
    data["counts"][level] = data["counts"].get(level, 0) + 1
    data["entries"].append({
        "time": datetime.now().strftime("%H:%M:%S"),
        "level": level,
        "source": source,
        "message": message,
    })
    # Cắt bớt dòng cũ nhất nếu vượt giới hạn
    if len(data["entries"]) > MAX_ENTRIES:
        data["entries"] = data["entries"][-MAX_ENTRIES:]
    _save(data)


def info(source: str, message: str):
    record("info", source, message)


def warning(source: str, message: str):
    record("warning", source, message)


def error(source: str, message: str):
    record("error", source, message)


def get_today() -> dict:
    """Trả về nhật ký hôm nay + trạng thái tổng quát cho trang Admin."""
    data = _load()
    counts = data["counts"]
    if counts.get("error", 0) > 0:
        status = "error"
    elif counts.get("warning", 0) > 0:
        status = "warning"
    else:
        status = "ok"
    last_heartbeat = None
    for entry in reversed(data["entries"]):
        if entry.get("source") == "heartbeat":
            last_heartbeat = entry.get("time")
            break
    return {
        "date": data["date"],
        "counts": counts,
        "entries": data["entries"],
        "status": status,
        "last_heartbeat": last_heartbeat,
    }
