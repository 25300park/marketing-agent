"""
Phase 1-N-2
Read-only REST API Connector

Rules:
- HTTP GET only.
- External data always starts as PROVIDED.
- Connector cannot create VERIFIED facts.
- Authentication secrets are never returned or logged.
"""

import os
import time
from datetime import datetime, timezone
from urllib.parse import urljoin

import requests

from gemini_bridge import (
    create_connector_record,
    create_connector_result,
)


REST_API_SOURCE_TYPE = "API"

SUPPORTED_AUTH_TYPES = {
    "NONE",
    "BEARER",
}


def get_rest_api_config():
    return {
        "source_id": str(
            os.getenv(
                "REST_API_SOURCE_ID",
                "SOURCE_REST_API",
            )
        ).strip(),

        "connector_id": str(
            os.getenv(
                "REST_API_CONNECTOR_ID",
                "CONNECTOR_REST_API",
            )
        ).strip(),

        "base_url": str(
            os.getenv(
                "REST_API_BASE_URL",
                ""
            )
        ).strip(),

        "path": str(
            os.getenv(
                "REST_API_PATH",
                "/listings",
            )
        ).strip(),

        "timeout_seconds": str(
            os.getenv(
                "REST_API_TIMEOUT_SECONDS",
                "10",
            )
        ).strip(),

        "max_retries": str(
            os.getenv(
                "REST_API_MAX_RETRIES",
                "3",
            )
        ).strip(),

        "backoff_base_seconds": str(
            os.getenv(
                "REST_API_BACKOFF_BASE_SECONDS",
                "1",
            )
        ).strip(),

        "backoff_max_seconds": str(
            os.getenv(
                "REST_API_BACKOFF_MAX_SECONDS",
                "8",
            )
        ).strip(),

        "auth_type": str(
            os.getenv(
                "REST_API_AUTH_TYPE",
                "NONE",
            )
        ).strip().upper(),

        "token": str(
            os.getenv(
                "REST_API_TOKEN",
                ""
            )
        ).strip(),

        "verification_status":
            "PROVIDED",

        "read_only":
            True,
    }


def validate_rest_api_config(config=None):
    config = (
        config
        if config is not None
        else get_rest_api_config()
    )

    if not isinstance(config, dict):
        raise ValueError(
            "REST_API_CONFIG_INVALID"
        )

    if not str(
        config.get(
            "base_url",
            ""
        )
    ).strip():
        raise ValueError(
            "REST_API_BASE_URL_REQUIRED"
        )

    if not str(
        config.get(
            "path",
            ""
        )
    ).strip():
        raise ValueError(
            "REST_API_PATH_REQUIRED"
        )

    try:
        timeout = float(
            config.get(
                "timeout_seconds",
                10,
            )
        )
    except Exception:
        raise ValueError(
            "REST_API_TIMEOUT_INVALID"
        )

    if timeout <= 0 or timeout > 60:
        raise ValueError(
            "REST_API_TIMEOUT_INVALID"
        )

    try:
        max_retries = int(
            config.get(
                "max_retries",
                3,
            )
        )

        backoff_base_seconds = float(
            config.get(
                "backoff_base_seconds",
                1,
            )
        )

        backoff_max_seconds = float(
            config.get(
                "backoff_max_seconds",
                8,
            )
        )

    except Exception:
        raise ValueError(
            "REST_API_RETRY_POLICY_INVALID"
        )

    if (
        max_retries < 0
        or
        max_retries > 10
    ):
        raise ValueError(
            "REST_API_MAX_RETRIES_INVALID"
        )

    if (
        backoff_base_seconds < 0
        or
        backoff_base_seconds > 60
    ):
        raise ValueError(
            "REST_API_BACKOFF_BASE_INVALID"
        )

    if (
        backoff_max_seconds < 0
        or
        backoff_max_seconds > 300
        or
        backoff_max_seconds
        < backoff_base_seconds
    ):
        raise ValueError(
            "REST_API_BACKOFF_MAX_INVALID"
        )

    auth_type = str(
        config.get(
            "auth_type",
            "NONE",
        )
    ).strip().upper()

    if auth_type not in SUPPORTED_AUTH_TYPES:
        raise ValueError(
            "REST_API_AUTH_TYPE_INVALID"
        )

    if (
        auth_type == "BEARER"
        and not str(
            config.get(
                "token",
                ""
            )
        ).strip()
    ):
        raise ValueError(
            "REST_API_TOKEN_REQUIRED"
        )

    if (
        config.get(
            "verification_status"
        )
        != "PROVIDED"
    ):
        raise ValueError(
            "REST_API_VERIFICATION_ESCALATION_BLOCKED"
        )

    if (
        config.get(
            "read_only"
        )
        is not True
    ):
        raise ValueError(
            "REST_API_CONNECTOR_MUST_BE_READ_ONLY"
        )

    return {
        "ok": True,
        "read_only": True,
        "verification_status":
            "PROVIDED",
        "auth_type":
            auth_type,
        "timeout_seconds":
            timeout,

        "max_retries":
            max_retries,

        "backoff_base_seconds":
            backoff_base_seconds,

        "backoff_max_seconds":
            backoff_max_seconds,
    }


def _build_headers(config):
    headers = {
        "Accept":
            "application/json",
    }

    if (
        str(
            config.get(
                "auth_type",
                "NONE",
            )
        ).upper()
        == "BEARER"
    ):
        headers[
            "Authorization"
        ] = (
            "Bearer "
            + str(
                config.get(
                    "token",
                    ""
                )
            )
        )

    return headers


RETRYABLE_HTTP_STATUS_CODES = {
    429,
    500,
    502,
    503,
    504,
}


def _is_retryable_rest_exception(exc):
    """
    Retry transport-level transient failures only.
    """

    return isinstance(
        exc,
        (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
        )
    )


def _calculate_backoff_seconds(
    retry_index,
    base_seconds,
    max_seconds,
):
    """
    retry_index starts at 0.
    Sequence with base=1:
    1, 2, 4, 8...
    """

    delay = (
        float(base_seconds)
        * (2 ** retry_index)
    )

    return min(
        delay,
        float(max_seconds),
    )


def fetch_rest_api_records(
    config=None,
    session=None,
):
    config = (
        config
        if config is not None
        else get_rest_api_config()
    )

    validation = (
        validate_rest_api_config(
            config
        )
    )

    base_url = (
        str(
            config["base_url"]
        ).rstrip("/")
        + "/"
    )

    path = str(
        config["path"]
    ).lstrip("/")

    url = urljoin(
        base_url,
        path,
    )

    client = (
        session
        if session is not None
        else requests
    )

    max_retries = int(
        validation[
            "max_retries"
        ]
    )

    backoff_base = float(
        validation[
            "backoff_base_seconds"
        ]
    )

    backoff_max = float(
        validation[
            "backoff_max_seconds"
        ]
    )

    attempt = 0

    while True:

        try:
            response = client.get(
                url,
                headers=
                    _build_headers(
                        config
                    ),
                timeout=
                    validation[
                        "timeout_seconds"
                    ],
            )

            status_code = int(
                response.status_code
            )

            # Retry only explicitly transient HTTP statuses.
            if (
                status_code
                in RETRYABLE_HTTP_STATUS_CODES
            ):
                if attempt < max_retries:

                    delay = (
                        _calculate_backoff_seconds(
                            attempt,
                            backoff_base,
                            backoff_max,
                        )
                    )

                    attempt += 1

                    if delay > 0:
                        time.sleep(
                            delay
                        )

                    continue

            # 4xx such as 400/401/403/404 reaches here
            # and is NOT retried.
            response.raise_for_status()

            break

        except Exception as exc:

            retryable = (
                _is_retryable_rest_exception(
                    exc
                )
            )

            if (
                retryable
                and
                attempt < max_retries
            ):

                delay = (
                    _calculate_backoff_seconds(
                        attempt,
                        backoff_base,
                        backoff_max,
                    )
                )

                attempt += 1

                if delay > 0:
                    time.sleep(
                        delay
                    )

                continue

            raise

    # JSON/schema/normalization errors occur after the retry loop.
    # They must not trigger another HTTP request.
    data = response.json()

    if isinstance(data, dict):
        records = data.get(
            "records",
            data.get(
                "listings"
            )
        )
    else:
        records = data

    if not isinstance(
        records,
        list
    ):
        raise ValueError(
            "REST_API_RECORDS_INVALID"
        )

    for record in records:
        if not isinstance(
            record,
            dict
        ):
            raise ValueError(
                "REST_API_RECORD_INVALID"
            )

    return records


def normalize_rest_listing_row(payload):
    """
    Phase 1-N-3
    Normalize REST API listing into the same canonical
    listing schema used by Google Sheets.

    External data always remains PROVIDED.
    """

    if not isinstance(payload, dict):
        raise ValueError(
            "REST_LISTING_PAYLOAD_INVALID"
        )

    external_listing_id = str(
        payload.get(
            "external_listing_id",
            payload.get(
                "listing_id",
                payload.get(
                    "id",
                    ""
                )
            )
        )
    ).strip()

    property_name = str(
        payload.get(
            "property_name",
            ""
        )
    ).strip()

    location = str(
        payload.get(
            "location",
            ""
        )
    ).strip()

    bedrooms_raw = payload.get(
        "bedrooms",
        ""
    )

    rent_raw = payload.get(
        "monthly_rent",
        payload.get(
            "rent",
            ""
        )
    )

    if not external_listing_id:
        raise ValueError(
            "EXTERNAL_LISTING_ID_REQUIRED"
        )

    if not property_name:
        raise ValueError(
            "PROPERTY_NAME_REQUIRED"
        )

    if not location:
        raise ValueError(
            "LOCATION_REQUIRED"
        )

    try:
        bedrooms = int(
            str(
                bedrooms_raw
            ).strip()
        )
    except Exception:
        raise ValueError(
            "BEDROOMS_INVALID"
        )

    rent_text = (
        str(
            rent_raw
        )
        .replace(",", "")
        .replace("₱", "")
        .replace("PHP", "")
        .replace("php", "")
        .strip()
    )

    try:
        monthly_rent = int(
            float(
                rent_text
            )
        )
    except Exception:
        raise ValueError(
            "MONTHLY_RENT_INVALID"
        )

    if bedrooms < 0:
        raise ValueError(
            "BEDROOMS_INVALID"
        )

    if monthly_rent < 0:
        raise ValueError(
            "MONTHLY_RENT_INVALID"
        )

    return {
        "external_listing_id":
            external_listing_id,
        "property_name":
            property_name,
        "location":
            location,
        "bedrooms":
            bedrooms,
        "monthly_rent":
            monthly_rent,
        "currency":
            "PHP",
        "source_type":
            "API",
        "verification_status":
            "PROVIDED",
    }



def build_rest_api_connector_result(
    connector_id,
    source_id,
    config=None,
    session=None,
):
    config = (
        config
        if config is not None
        else get_rest_api_config()
    )

    records = fetch_rest_api_records(
        config=config,
        session=session,
    )

    retrieved_at = (
        datetime.now(
            timezone.utc
        ).isoformat()
    )

    canonical_records = []

    for index, raw_payload in enumerate(
        records,
        start=1,
    ):
        payload = normalize_rest_listing_row(
            raw_payload
        )

        external_id = str(
            payload[
                "external_listing_id"
            ]
        ).strip()

        record = create_connector_record(
            external_record_id=
                external_id,
            source_id=
                source_id,
            payload=
                payload,
            source_reference=
                (
                    str(
                        config[
                            "base_url"
                        ]
                    ).rstrip("/")
                    +
                    "/"
                    +
                    str(
                        config[
                            "path"
                        ]
                    ).lstrip("/")
                ),
            retrieved_at=
                retrieved_at,
        )

        canonical_records.append(
            record
        )

    return create_connector_result(
        connector_id=
            connector_id,
        source_id=
            source_id,
        records=
            canonical_records,
    )
