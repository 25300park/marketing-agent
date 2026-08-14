"""
Phase 1-Q-4
DEV / TEST / PROD Configuration Profiles
"""

import os


VALID_ENVIRONMENTS = {
    "development",
    "test",
    "production",
}


PROFILE_DEFAULTS = {

    "development": {
        "host": "127.0.0.1",
        "port": 5000,
        "debug": True,
        "testing": False,
        "waitress_threads": 4,
    },

    "test": {
        "host": "127.0.0.1",
        "port": 5001,
        "debug": False,
        "testing": True,
        "waitress_threads": 2,
    },

    "production": {
        "host": "0.0.0.0",
        "port": 5000,
        "debug": False,
        "testing": False,
        "waitress_threads": 8,
    },
}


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


def get_app_environment():
    value = str(
        os.getenv(
            "APP_ENV",
            "development",
        )
    ).strip().lower()

    if value not in VALID_ENVIRONMENTS:
        raise RuntimeError(
            "APP_ENV_INVALID:"
            + value
        )

    return value


def get_app_config():
    environment = (
        get_app_environment()
    )

    defaults = dict(
        PROFILE_DEFAULTS[
            environment
        ]
    )

    config = {
        "environment":
            environment,

        "host":
            str(
                os.getenv(
                    "APP_HOST",
                    defaults["host"],
                )
            ).strip(),

        "port":
            _read_int(
                "APP_PORT",
                defaults["port"],
                1,
                65535,
            ),

        "waitress_threads":
            _read_int(
                "WAITRESS_THREADS",
                defaults[
                    "waitress_threads"
                ],
                1,
                64,
            ),

        "debug":
            bool(
                defaults[
                    "debug"
                ]
            ),

        "testing":
            bool(
                defaults[
                    "testing"
                ]
            ),
    }

    # Production invariants are not overridable.
    if environment == "production":

        config[
            "debug"
        ] = False

        config[
            "testing"
        ] = False

    return config


def validate_app_config():
    config = (
        get_app_config()
    )

    errors = []

    if not config.get(
        "host"
    ):
        errors.append(
            "APP_HOST_EMPTY"
        )

    if (
        config[
            "environment"
        ]
        == "production"
        and
        config[
            "debug"
        ]
    ):
        errors.append(
            "PRODUCTION_DEBUG_ENABLED"
        )

    if (
        config[
            "environment"
        ]
        == "production"
        and
        config[
            "testing"
        ]
    ):
        errors.append(
            "PRODUCTION_TESTING_ENABLED"
        )

    return {
        "ok":
            len(errors) == 0,

        "environment":
            config[
                "environment"
            ],

        "config":
            config,

        "errors":
            errors,
    }
