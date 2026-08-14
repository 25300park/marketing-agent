"""
Phase 1-M
Google Sheets External Data Connector

Safety rules:
- External Sheet data always starts as PROVIDED.
- Connector cannot create VERIFIED facts.
- Connector is read-only.
- Raw records are passed to the existing Phase 1-L pipeline.
"""

import os
from datetime import datetime, timezone

from google.oauth2 import service_account
from googleapiclient.discovery import build

from gemini_bridge import (
    create_connector_record,
    create_connector_result,
)


GOOGLE_SHEETS_SOURCE_TYPE = "GOOGLE_SHEET"

GOOGLE_SHEETS_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets.readonly"
]


def get_google_sheets_config():
    return {
        "service_account_file": str(
            os.getenv(
                "GOOGLE_SERVICE_ACCOUNT_FILE",
                ""
            )
        ).strip(),

        "sheet_id": str(
            os.getenv(
                "GOOGLE_SHEET_ID",
                ""
            )
        ).strip(),

        "sheet_range": str(
            os.getenv(
                "GOOGLE_SHEET_RANGE",
                "Listings!A:Z"
            )
        ).strip(),

        "source_type":
            GOOGLE_SHEETS_SOURCE_TYPE,

        "verification_status":
            "PROVIDED",

        "read_only":
            True,
    }


def validate_google_sheets_config(config=None):
    config = (
        config
        if config is not None
        else get_google_sheets_config()
    )

    if not isinstance(config, dict):
        raise ValueError(
            "GOOGLE_SHEETS_CONFIG_INVALID"
        )

    if not str(
        config.get(
            "service_account_file",
            ""
        )
    ).strip():
        raise ValueError(
            "GOOGLE_SERVICE_ACCOUNT_FILE_REQUIRED"
        )

    if not str(
        config.get(
            "sheet_id",
            ""
        )
    ).strip():
        raise ValueError(
            "GOOGLE_SHEET_ID_REQUIRED"
        )

    if not str(
        config.get(
            "sheet_range",
            ""
        )
    ).strip():
        raise ValueError(
            "GOOGLE_SHEET_RANGE_REQUIRED"
        )

    if (
        config.get(
            "verification_status"
        )
        != "PROVIDED"
    ):
        raise ValueError(
            "GOOGLE_SHEET_VERIFICATION_ESCALATION_BLOCKED"
        )

    if (
        config.get(
            "read_only"
        )
        is not True
    ):
        raise ValueError(
            "GOOGLE_SHEET_CONNECTOR_MUST_BE_READ_ONLY"
        )

    return {
        "ok": True,
        "source_type":
            GOOGLE_SHEETS_SOURCE_TYPE,
        "read_only": True,
        "verification_status":
            "PROVIDED",
    }


def build_google_sheets_service(config=None):
    config = (
        config
        if config is not None
        else get_google_sheets_config()
    )

    validate_google_sheets_config(
        config
    )

    credentials = (
        service_account
        .Credentials
        .from_service_account_file(
            config[
                "service_account_file"
            ],
            scopes=
                GOOGLE_SHEETS_SCOPES
        )
    )

    return build(
        "sheets",
        "v4",
        credentials=credentials,
        cache_discovery=False
    )


def fetch_google_sheet_values(
    config=None,
    service=None
):
    config = (
        config
        if config is not None
        else get_google_sheets_config()
    )

    validate_google_sheets_config(
        config
    )

    if service is None:
        service = (
            build_google_sheets_service(
                config
            )
        )

    response = (
        service
        .spreadsheets()
        .values()
        .get(
            spreadsheetId=
                config["sheet_id"],
            range=
                config["sheet_range"]
        )
        .execute()
    )

    values = response.get(
        "values",
        []
    )

    if not isinstance(
        values,
        list
    ):
        raise ValueError(
            "GOOGLE_SHEETS_VALUES_INVALID"
        )

    return values


def rows_to_dicts(values):
    """
    First row is treated as header.
    Empty trailing cells are allowed.
    """

    if not values:
        return []

    header = [
        str(cell).strip()
        for cell in values[0]
    ]

    if not any(header):
        raise ValueError(
            "GOOGLE_SHEETS_HEADER_EMPTY"
        )

    if len(set(header)) != len(header):
        raise ValueError(
            "GOOGLE_SHEETS_DUPLICATE_HEADER"
        )

    records = []

    for row_number, row in enumerate(
        values[1:],
        start=2
    ):
        if not any(
            str(cell).strip()
            for cell in row
        ):
            continue

        payload = {}

        for index, column in enumerate(
            header
        ):
            if not column:
                continue

            value = (
                row[index]
                if index < len(row)
                else ""
            )

            payload[
                column
            ] = value

        records.append(
            {
                "row_number":
                    row_number,
                "payload":
                    payload
            }
        )

    return records


def build_google_sheet_connector_result(
    connector_id,
    source_id,
    config=None,
    service=None
):
    config = (
        config
        if config is not None
        else get_google_sheets_config()
    )

    values = fetch_google_sheet_values(
        config=config,
        service=service
    )

    rows = normalize_google_sheet_rows(
        values
    )

    records = []

    retrieved_at = (
        datetime.now(
            timezone.utc
        ).isoformat()
    )

    for item in rows:
        row_number = (
            item[
                "row_number"
            ]
        )

        payload = (
            item[
                "normalized_payload"
            ]
        )

        external_record_id = (
            f"{config['sheet_id']}"
            f":{config['sheet_range']}"
            f":ROW_{row_number}"
        )

        source_reference = (
            f"google-sheet://"
            f"{config['sheet_id']}"
            f"/{config['sheet_range']}"
            f"#row={row_number}"
        )

        record = (
            create_connector_record(
                external_record_id=
                    external_record_id,
                source_id=
                    source_id,
                payload=
                    payload,
                source_reference=
                    source_reference,
                retrieved_at=
                    retrieved_at
            )
        )

        records.append(
            record
        )

    return create_connector_result(
        connector_id=
            connector_id,
        source_id=
            source_id,
        records=
            records
    )


def normalize_listing_row(payload):
    """
    Phase 1-M-4
    Normalize Google Sheet listing row into canonical listing payload.

    Safety:
    - External data remains PROVIDED.
    - No automatic VERIFIED promotion.
    """

    if not isinstance(payload, dict):
        raise ValueError(
            "GOOGLE_SHEET_ROW_INVALID"
        )

    listing_id = str(
        payload.get(
            "listing_id",
            ""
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

    bedrooms_raw = str(
        payload.get(
            "bedrooms",
            ""
        )
    ).strip()

    rent_raw = str(
        payload.get(
            "rent",
            ""
        )
    ).strip()

    if not listing_id:
        raise ValueError(
            "LISTING_ID_REQUIRED"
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
            bedrooms_raw
        )
    except Exception:
        raise ValueError(
            "BEDROOMS_INVALID"
        )

    if bedrooms < 0:
        raise ValueError(
            "BEDROOMS_INVALID"
        )

    normalized_rent = (
        rent_raw
        .replace(",", "")
        .replace("₱", "")
        .replace("PHP", "")
        .replace("php", "")
        .strip()
    )

    try:
        monthly_rent = int(
            float(
                normalized_rent
            )
        )
    except Exception:
        raise ValueError(
            "RENT_INVALID"
        )

    if monthly_rent < 0:
        raise ValueError(
            "RENT_INVALID"
        )

    return {
        "external_listing_id":
            listing_id,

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
            GOOGLE_SHEETS_SOURCE_TYPE,

        "verification_status":
            "PROVIDED",
    }


def normalize_google_sheet_rows(values):
    """
    Convert Google Sheet API values into normalized listing records.
    """

    rows = rows_to_dicts(
        values
    )

    normalized = []

    for item in rows:
        normalized.append(
            {
                "row_number":
                    item[
                        "row_number"
                    ],

                "normalized_payload":
                    normalize_listing_row(
                        item[
                            "payload"
                        ]
                    ),
            }
        )

    return normalized
