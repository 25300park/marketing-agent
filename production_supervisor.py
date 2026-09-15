"""
Phase 1-Q-6
Production Process Supervisor

Responsibilities:
- launch production_server.py
- restart on abnormal process exit
- exponential restart backoff
- reset backoff after stable runtime
- graceful termination
"""

import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

from dotenv import load_dotenv

from src.foundations.logging_config import (
    configure_logging,
)


BASE_DIR = Path(
    __file__
).resolve().parent

load_dotenv(
    BASE_DIR / ".env"
)

logger = configure_logging(
    "mrhomes.supervisor",
    "supervisor.log",
)


_STOP_EVENT = threading.Event()
_CHILD = None


def _read_float(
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
        value = float(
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


RESTART_DELAY_SECONDS = (
    _read_float(
        "SUPERVISOR_RESTART_DELAY_SECONDS",
        3,
        0.1,
        300,
    )
)

MAX_RESTART_DELAY_SECONDS = (
    _read_float(
        "SUPERVISOR_MAX_RESTART_DELAY_SECONDS",
        30,
        RESTART_DELAY_SECONDS,
        900,
    )
)

STABLE_RUNTIME_SECONDS = (
    _read_float(
        "SUPERVISOR_STABLE_RUNTIME_SECONDS",
        60,
        1,
        3600,
    )
)


def calculate_restart_delay(
    failure_count,
):
    failure_count = max(
        1,
        int(
            failure_count
        ),
    )

    delay = (
        RESTART_DELAY_SECONDS
        * (
            2
            ** (
                failure_count - 1
            )
        )
    )

    return min(
        delay,
        MAX_RESTART_DELAY_SECONDS,
    )


def build_server_command():
    return [
        sys.executable,
        str(
            BASE_DIR
            / "production_server.py"
        ),
    ]


def validate_supervisor_environment():
    server_path = (
        BASE_DIR
        / "production_server.py"
    )

    errors = []

    if not server_path.exists():
        errors.append(
            "PRODUCTION_SERVER_NOT_FOUND"
        )

    return {
        "ok":
            len(errors) == 0,

        "server":
            str(
                server_path
            ),

        "python":
            sys.executable,

        "errors":
            errors,
    }


def _terminate_child():
    global _CHILD

    child = _CHILD

    if (
        child is None
        or
        child.poll()
        is not None
    ):
        return

    try:
        child.terminate()

        child.wait(
            timeout=10
        )

    except Exception:
        try:
            child.kill()
        except Exception:
            pass


def request_shutdown(
    *_args,
):
    _STOP_EVENT.set()
    _terminate_child()


def run_supervisor():
    global _CHILD

    validation = (
        validate_supervisor_environment()
    )

    if not validation.get(
        "ok"
    ):
        raise RuntimeError(
            "SUPERVISOR_ENVIRONMENT_INVALID:"
            + str(
                validation
            )
        )

    failure_count = 0

    logger.info(
        "[SUPERVISOR_START] python=%s",
        sys.executable,
    )

    while not _STOP_EVENT.is_set():

        started_at = time.monotonic()

        command = (
            build_server_command()
        )

        logger.info(
            "[SUPERVISOR_CHILD_START] command=%s",
            command[0],
        )

        try:
            _CHILD = subprocess.Popen(
                command,
                cwd=str(
                    BASE_DIR
                ),
            )

            return_code = (
                _CHILD.wait()
            )

        except KeyboardInterrupt:
            request_shutdown()
            break

        finally:
            runtime_seconds = (
                time.monotonic()
                - started_at
            )

            _CHILD = None

        if _STOP_EVENT.is_set():
            break

        if (
            runtime_seconds
            >= STABLE_RUNTIME_SECONDS
        ):
            failure_count = 0

        failure_count += 1

        delay = (
            calculate_restart_delay(
                failure_count
            )
        )

        logger.warning(
            (
                "[SUPERVISOR_CHILD_EXIT]"
                " code=%s"
                " runtime=%.2f"
                " restart_in=%.2f"
            ),
            return_code,
            runtime_seconds,
            delay,
        )

        _STOP_EVENT.wait(
            delay
        )

    logger.info(
        "[SUPERVISOR_STOP]"
    )

    return {
        "ok": True,
        "stopped": True,
    }


def _install_signal_handlers():
    signal.signal(
        signal.SIGINT,
        request_shutdown,
    )

    if hasattr(
        signal,
        "SIGTERM"
    ):
        signal.signal(
            signal.SIGTERM,
            request_shutdown,
        )


if __name__ == "__main__":

    if (
        "--check"
        in sys.argv
    ):
        result = (
            validate_supervisor_environment()
        )

        print(
            result
        )

        raise SystemExit(
            0
            if result.get(
                "ok"
            )
            else 1
        )

    _install_signal_handlers()
    run_supervisor()
