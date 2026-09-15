"""
Phase 1-Q-2 / 1-Q-4
MRHOMES Marketing Agent
Production Waitress Server
"""

from dotenv import load_dotenv
from waitress import serve

from src.foundations.logging_config import (
    configure_logging,
)


load_dotenv(
    dotenv_path=".env"
)

logger = configure_logging(
    "mrhomes.production",
    "production.log",
)


from secret_governance import (
    get_secret_governance_report,
)

from src.foundations.app_config import (
    get_app_config,
    validate_app_config,
)


secret_report = (
    get_secret_governance_report()
)

if not secret_report.get(
    "ok"
):
    raise RuntimeError(
        "SECRET_GOVERNANCE_FAILED:"
        + str(
            secret_report
        )
    )


config_report = (
    validate_app_config()
)

if not config_report.get(
    "ok"
):
    raise RuntimeError(
        "APP_CONFIGURATION_INVALID:"
        + str(
            config_report
        )
    )


CONFIG = (
    get_app_config()
)


from wsgi import application


if __name__ == "__main__":

    if (
        CONFIG[
            "environment"
        ]
        != "production"
    ):
        print(
            "[PRODUCTION_SERVER_WARNING]"
            " APP_ENV="
            + CONFIG[
                "environment"
            ]
        )

    logger.info(
        "[PRODUCTION_SERVER_START]"
        " env=%s"
        " host=%s"
        " port=%s"
        " threads=%s",
        CONFIG["environment"],
        CONFIG["host"],
        CONFIG["port"],
        CONFIG["waitress_threads"],
    )

    serve(
        application,
        host=CONFIG[
            "host"
        ],
        port=CONFIG[
            "port"
        ],
        threads=CONFIG[
            "waitress_threads"
        ],
    )
