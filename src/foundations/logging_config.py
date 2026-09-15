"""
Phase 1-Q-8
Production Logging / Rotation / Retention
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path


BASE_DIR = Path(
    __file__
).resolve().parent


def _read_int(
    key,
    default,
    minimum,
    maximum,
):
    raw = str(
        os.getenv(
            key,
            default,
        )
    ).strip()

    try:
        value = int(
            raw
        )
    except Exception:
        raise RuntimeError(
            f"{key}_INVALID"
        )

    if (
        value < minimum
        or
        value > maximum
    ):
        raise RuntimeError(
            f"{key}_INVALID"
        )

    return value


def get_logging_config():

    log_dir_raw = str(
        os.getenv(
            "LOG_DIR",
            "logs",
        )
    ).strip()

    log_dir = Path(
        log_dir_raw
    )

    if not log_dir.is_absolute():
        log_dir = (
            BASE_DIR
            / log_dir
        )

    level_name = str(
        os.getenv(
            "LOG_LEVEL",
            "INFO",
        )
    ).strip().upper()

    level = getattr(
        logging,
        level_name,
        None,
    )

    if not isinstance(
        level,
        int,
    ):
        raise RuntimeError(
            "LOG_LEVEL_INVALID"
        )

    return {
        "log_dir":
            log_dir,

        "level":
            level,

        "level_name":
            level_name,

        "max_bytes":
            _read_int(
                "LOG_MAX_BYTES",
                5242880,
                1024,
                1073741824,
            ),

        "backup_count":
            _read_int(
                "LOG_BACKUP_COUNT",
                10,
                1,
                1000,
            ),
    }


def configure_logging(
    logger_name="mrhomes",
    filename="application.log",
):
    config = (
        get_logging_config()
    )

    log_dir = config[
        "log_dir"
    ]

    log_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    logger = logging.getLogger(
        logger_name
    )

    logger.setLevel(
        config[
            "level"
        ]
    )

    logger.propagate = False

    # Idempotent configuration.
    if getattr(
        logger,
        "_mrhomes_configured",
        False,
    ):
        return logger

    formatter = logging.Formatter(
        (
            "%(asctime)s "
            "%(levelname)s "
            "%(name)s "
            "%(process)d "
            "%(threadName)s "
            "%(message)s"
        )
    )

    file_handler = (
        RotatingFileHandler(
            log_dir / filename,
            maxBytes=config[
                "max_bytes"
            ],
            backupCount=config[
                "backup_count"
            ],
            encoding="utf-8",
        )
    )

    file_handler.setLevel(
        config[
            "level"
        ]
    )

    file_handler.setFormatter(
        formatter
    )

    console_handler = (
        logging.StreamHandler()
    )

    console_handler.setLevel(
        config[
            "level"
        ]
    )

    console_handler.setFormatter(
        formatter
    )

    logger.addHandler(
        file_handler
    )

    logger.addHandler(
        console_handler
    )

    logger._mrhomes_configured = True

    return logger
