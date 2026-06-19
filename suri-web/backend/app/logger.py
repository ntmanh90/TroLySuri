import io
import logging
import sys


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


def get_logger() -> logging.Logger:
    return logging.getLogger("suri")
