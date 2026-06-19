import logging
import sys


def configure_logging(level: int = logging.INFO) -> None:
    """Configure application loggers to write consistently to stdout."""
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    if not root_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
            )
        )
        root_logger.addHandler(handler)

    for handler in root_logger.handlers:
        handler.setLevel(level)

    app_logger = logging.getLogger("app")
    app_logger.setLevel(level)
    app_logger.disabled = False
    app_logger.propagate = True

    for logger_name in ("SURI", "suri"):
        suri_logger = logging.getLogger(logger_name)
        suri_logger.setLevel(level)
        suri_logger.disabled = False
        suri_logger.propagate = not suri_logger.handlers
        for handler in suri_logger.handlers:
            handler.setLevel(level)

    # Some server logging configurations disable loggers that already existed
    # when dictConfig was applied. Re-enable application loggers explicitly.
    for logger_name, configured_logger in logging.Logger.manager.loggerDict.items():
        if not isinstance(configured_logger, logging.Logger):
            continue
        if logger_name == "app" or logger_name.startswith("app."):
            configured_logger.setLevel(level)
            configured_logger.disabled = False
            configured_logger.propagate = True
            for handler in configured_logger.handlers:
                handler.setLevel(level)

    # Uvicorn installs its own handlers. Align their levels with the app so
    # module-level loggers such as app.services.* are not filtered out.
    for logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logging.getLogger(logger_name).setLevel(level)
