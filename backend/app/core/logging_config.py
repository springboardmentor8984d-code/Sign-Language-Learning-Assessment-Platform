"""
logging_config.py
--------------------
Sprint 1 / Phase 8: one place that sets up Python's standard logging
module for the whole app. Call configure_logging() once, at startup
(see app/main.py).

Design choices:
  - Plain stdlib `logging`, no new dependency.
  - One shared formatter/handler setup; every module gets its logger
    via `logging.getLogger(__name__)` as usual.
  - Per-frame inference details go to DEBUG (silent by default) so
    normal runs aren't flooded with one line per video frame -
    lifecycle events (startup, model loaded, auth failures, report
    generation, unexpected errors) go to INFO/WARNING/ERROR.
  - Never log secrets, tokens, passwords, or full images - see the
    call sites in auth_service.py / predictor.py, which log metadata
    (model_version, confidence, timing) only.
"""

import logging
import sys

from app.core.config import settings

_CONFIGURED = False


def configure_logging() -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return

    level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers = [handler]

    # Quiet down noisy third-party loggers unless we're specifically debugging them.
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING if level > logging.DEBUG else level)

    _CONFIGURED = True
