import io
import logging
import sys


class _SystemLogHandler(logging.Handler):
    """Chuyển mọi bản ghi mức WARNING trở lên vào nhật ký hệ thống.

    Nhờ vậy mọi lời gọi `log.error(...)`/`log.warning(...)` sẵn có trong code
    (watchdog nhắc, kiosk, lỗi load file...) tự động được lưu lại mà không phải
    sửa từng chỗ. Handler không bao giờ được ném lỗi ra ngoài.
    """

    def emit(self, record: logging.LogRecord) -> None:
        try:
            if record.levelno < logging.WARNING:
                return
            # Lazy import: tránh vòng import lúc nạp module logger.
            from app.services import system_log_service as slog
            level = "error" if record.levelno >= logging.ERROR else "warning"
            slog.record(level, record.module, record.getMessage())
        except Exception:
            pass


def setup_logging() -> None:
    log = logging.getLogger("suri")
    log.setLevel(logging.INFO)
    log.propagate = False
    log.handlers.clear()

    try:
        stream = io.TextIOWrapper(
            sys.stderr.buffer,
            encoding="utf-8",
            errors="replace",
            line_buffering=True,
        )
    except AttributeError:
        stream = sys.stderr

    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter(
        "%(asctime)s.%(msecs)03d [SURI] %(message)s",
        datefmt="%H:%M:%S",
    ))
    log.addHandler(handler)
    log.addHandler(_SystemLogHandler())


def get_logger() -> logging.Logger:
    return logging.getLogger("suri")
