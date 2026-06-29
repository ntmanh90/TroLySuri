"""Mở/đóng cửa sổ trình duyệt nhỏ để phát lời nhắc (web đọc bằng Web Speech).

Backend chỉ *bật* cửa sổ; giọng đọc do trang /remind ở frontend phát. Mở bằng
Chrome/Edge kèm cờ autoplay để tiếng tự phát, không cần chạm màn hình.
"""
import os
import subprocess
import sys
import tempfile

from app.logger import get_logger

log = get_logger()

REMIND_URL = "http://localhost:3000/remind"

# Ưu tiên Chrome, fallback Edge (đều có sẵn trên máy Windows 11)
_BROWSER_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

_USER_DATA_DIR = os.path.join(tempfile.gettempdir(), "suri-remind-profile")

_proc: subprocess.Popen | None = None


def _find_browser() -> str | None:
    for path in _BROWSER_PATHS:
        if os.path.exists(path):
            return path
    return None


def is_window_open() -> bool:
    """Cửa sổ nhắc có đang mở không (tiến trình còn sống)."""
    return _proc is not None and _proc.poll() is None


def open_remind_window() -> bool:
    """Bật cửa sổ app nhỏ vào /remind. Trả True nếu đã mở (hoặc đang mở sẵn)."""
    global _proc

    if sys.platform != "win32":
        log.warning("   -> open_remind_window: chỉ hỗ trợ Windows, bỏ qua.")
        return False

    if is_window_open():
        log.info("   -> Cửa sổ nhắc đang mở sẵn, không mở thêm.")
        return True

    browser = _find_browser()
    if not browser:
        log.error("   -> Không tìm thấy Chrome/Edge để mở cửa sổ nhắc.")
        return False

    try:
        _proc = subprocess.Popen([
            browser,
            f"--app={REMIND_URL}",
            "--window-size=460,320",
            "--autoplay-policy=no-user-gesture-required",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={_USER_DATA_DIR}",
        ])
        log.info(f"   -> Đã bật cửa sổ nhắc ({os.path.basename(browser)}, pid={_proc.pid}).")
        return True
    except Exception as e:
        log.error(f"   -> Lỗi mở cửa sổ nhắc: {e}")
        _proc = None
        return False


def close_remind_window():
    """Đóng cửa sổ nhắc (đảm bảo tắt kể cả khi window.close() bị chặn)."""
    global _proc
    if _proc is None:
        return
    try:
        if _proc.poll() is None:
            _proc.terminate()
            log.info("   -> Đã đóng cửa sổ nhắc.")
    except Exception as e:
        log.error(f"   -> Lỗi đóng cửa sổ nhắc: {e}")
    finally:
        _proc = None
