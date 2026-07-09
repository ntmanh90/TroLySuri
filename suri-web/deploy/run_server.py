"""Điểm khởi động gói deploy tự chứa của Suri.

Bố cục gói (SuriApp/):
    python/         Python nhúng + thư viện đã cài (Lib/site-packages)
    app/            mã backend FastAPI
    web/            frontend đã build (vite build)
    data/           dữ liệu (môn học, thời khóa biểu, ảnh tải lên, ...)
    assets/suri.ico icon
    run_server.py   file này

Chạy uvicorn ở 127.0.0.1:8000 và tự mở trình duyệt. Vì frontend được phục vụ
cùng cổng với API nên không cần Node, không cần proxy, không vướng CORS.
"""
import os
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Bảo đảm import được gói `app` dù Python nhúng cấu hình sys.path qua file ._pth.
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

HOST = "127.0.0.1"
PORT = 8000
URL = f"http://localhost:{PORT}"


def _ensure_std_streams():
    """Khi chạy bằng pythonw.exe (double-click .vbs / shortcut Desktop) thì
    KHÔNG có console, nên sys.stdout/sys.stderr là None. Uvicorn khởi tạo
    formatter log gọi sys.stdout.isatty() -> AttributeError -> server chết
    ngay, cổng 8000 không mở, trình duyệt không bật (đúng triệu chứng: .vbs
    không chạy nhưng .bat chạy vì .bat có console thật). Chuyển hướng luồng
    None sang file log để server chạy được ở chế độ nền."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    try:
        stream = open(ROOT / "suri-server.log", "a", encoding="utf-8", buffering=1)
    except Exception:
        stream = open(os.devnull, "w")
    if sys.stdout is None:
        sys.stdout = stream
    if sys.stderr is None:
        sys.stderr = stream


def _open_browser():
    # Chờ server lắng nghe rồi mới mở trình duyệt (thăm dò cổng, không sleep mù).
    import socket

    for _ in range(60):  # tối đa ~30s
        try:
            with socket.create_connection((HOST, PORT), timeout=0.5):
                break
        except OSError:
            time.sleep(0.5)
    try:
        webbrowser.open(URL)
    except Exception:
        pass


def main():
    _ensure_std_streams()
    import uvicorn

    threading.Thread(target=_open_browser, daemon=True).start()
    # Không bật reload (môi trường chạy thật). log_level info để xem nhật ký.
    uvicorn.run("app.main:app", host=HOST, port=PORT, log_level="info")


if __name__ == "__main__":
    main()
