"""Khóa máy cho bé (kiosk): mở Chrome/Edge ở chế độ --kiosk vào trang của bé và
giữ nó luôn ở trạng thái toàn màn hình, ở phía trước.

Watchdog nền (poll mỗi vài giây):
- Tiến trình trình duyệt bị đóng (Alt+F4 / Ctrl+W) → bật lại.
- Cửa sổ bị thu nhỏ (minimize) → khôi phục.
- Cửa sổ không còn ở phía trước (Alt+Tab sang app khác) → đưa lên trước.

Chế độ --kiosk đã ẩn thanh tab và vô hiệu Ctrl+T (không mở được tab khác).

Bật bằng biến môi trường SURI_KIOSK=1 (mặc định TẮT để không phiền khi phát triển).
Chỉ chạy trên Windows; nền tảng khác sẽ bỏ qua.

Giới hạn: phím Windows (mở Start menu) là cấp hệ điều hành, web/Python không chặn
được — muốn chặn tuyệt đối cần Windows Assigned Access (kiosk OS).
"""
import asyncio
import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys
import tempfile

from app.logger import get_logger

log = get_logger()

KIOSK_URL = os.environ.get("SURI_KIOSK_URL", "http://localhost:3000")
POLL_SECONDS = 2
STARTUP_DELAY_SECONDS = 5  # chờ Vite (port 3000) sẵn sàng trước khi mở kiosk

# Ưu tiên Chrome, fallback Edge (đều có sẵn trên Windows 11)
_BROWSER_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

_USER_DATA_DIR = os.path.join(tempfile.gettempdir(), "suri-kiosk-profile")

_proc: "subprocess.Popen | None" = None

# ── Win32 (ctypes thuần, không cần pywin32) ───────────────────────────────────
SW_RESTORE = 9

if sys.platform == "win32":
    _user32 = ctypes.windll.user32
    _WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    # Khai báo restype để HWND không bị cắt còn 32-bit trên Windows 64-bit
    _user32.GetForegroundWindow.restype = wt.HWND
    _user32.GetForegroundWindow.argtypes = []
    _user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
    _user32.EnumWindows.argtypes = [_WNDENUMPROC, wt.LPARAM]
    _user32.IsWindowVisible.argtypes = [wt.HWND]
    _user32.IsIconic.argtypes = [wt.HWND]
    _user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
    _user32.SetForegroundWindow.argtypes = [wt.HWND]
    _user32.BringWindowToTop.argtypes = [wt.HWND]
else:
    _user32 = None


def is_enabled() -> bool:
    return sys.platform == "win32" and os.environ.get("SURI_KIOSK", "").strip().lower() in ("1", "true", "yes", "on")


def _find_browser() -> "str | None":
    for path in _BROWSER_PATHS:
        if os.path.exists(path):
            return path
    return None


def _launch() -> bool:
    global _proc
    browser = _find_browser()
    if not browser:
        log.error("   -> Kiosk: khong tim thay Chrome/Edge.")
        return False

    args = [
        browser,
        "--kiosk", KIOSK_URL,
        "--autoplay-policy=no-user-gesture-required",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-pinch",
        "--overscroll-history-navigation=0",
        f"--user-data-dir={_USER_DATA_DIR}",
    ]
    if "msedge" in os.path.basename(browser).lower():
        args.insert(3, "--edge-kiosk-type=fullscreen")

    try:
        _proc = subprocess.Popen(args)
        log.info(f"   -> Kiosk: da bat {os.path.basename(browser)} (pid={_proc.pid}) -> {KIOSK_URL}")
        return True
    except Exception as e:
        log.error(f"   -> Kiosk: loi mo trinh duyet: {e}")
        _proc = None
        return False


def _find_hwnd(pid: int) -> "int | None":
    """Tìm cửa sổ hiển thị đầu tiên thuộc tiến trình pid."""
    found: list = []

    def _cb(hwnd, _lparam):
        owner = wt.DWORD()
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and _user32.IsWindowVisible(hwnd):
            found.append(hwnd)
            return False  # dừng duyệt
        return True

    _user32.EnumWindows(_WNDENUMPROC(_cb), 0)
    return found[0] if found else None


def _restore_and_focus(hwnd: int):
    if _user32.IsIconic(hwnd):
        _user32.ShowWindow(hwnd, SW_RESTORE)
    _user32.BringWindowToTop(hwnd)
    _user32.SetForegroundWindow(hwnd)  # best-effort (Windows có thể chặn cướp foreground)


async def tick():
    global _proc
    # Trình duyệt đóng → bật lại
    if _proc is None or _proc.poll() is not None:
        log.info("   -> Kiosk: trinh duyet dong, bat lai.")
        _launch()
        return
    # Còn sống → đảm bảo không bị minimize / luôn ở phía trước
    hwnd = _find_hwnd(_proc.pid)
    if hwnd and (_user32.IsIconic(hwnd) or _user32.GetForegroundWindow() != hwnd):
        _restore_and_focus(hwnd)


async def run_loop():
    if not is_enabled():
        log.info("Kiosk: TAT (dat SURI_KIOSK=1 de bat khoa man hinh cho be).")
        return
    log.info("Kiosk watchdog: bat dau (poll moi %ds)." % POLL_SECONDS)
    await asyncio.sleep(STARTUP_DELAY_SECONDS)
    _launch()
    while True:
        try:
            await tick()
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log.error(f"Kiosk watchdog loi tick: {e}")
        await asyncio.sleep(POLL_SECONDS)


def shutdown():
    """Đóng trình duyệt kiosk khi backend tắt."""
    global _proc
    if _proc is not None and _proc.poll() is None:
        try:
            _proc.terminate()
            log.info("   -> Kiosk: da dong trinh duyet.")
        except Exception as e:
            log.error(f"   -> Kiosk: loi dong trinh duyet: {e}")
    _proc = None
