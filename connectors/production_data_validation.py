"""
Phase 1-R-6
Production Data Validation / Provenance Hardening
"""


REQUIRED_LISTING_FIELDS = {
    "external_listing_id",
    "property_name",
    "location",
    "bedrooms",
    "monthly_rent",
    "currency",
    "source_type",
    "verification_status",
}


ALLOWED_VERIFICATION_STATUS = {
    "PROVIDED",
}


def validate_production_listing_record(
    record,
):
    errors = []

    if not isinstance(
        record,
        dict,
    ):
        return {
            "ok": False,
            "errors": [
                "RECORD_NOT_OBJECT"
            ],
        }

    # Connector results use an ingestion envelope.
    # Canonical listing fields live inside payload.
    if (
        isinstance(
            record.get("payload"),
            dict,
        )
    ):
        wrapper = record
        record = record["payload"]

        wrapper_verification = str(
            wrapper.get(
                "verification_status",
                "",
            )
        ).strip().upper()

        payload_verification = str(
            record.get(
                "verification_status",
                "",
            )
        ).strip().upper()

        if (
            wrapper_verification
            and
            payload_verification
            and
            wrapper_verification
                != payload_verification
        ):
            errors.append(
                {
                    "code":
                        "VERIFICATION_STATUS_MISMATCH",
                }
            )

    missing = sorted(
        REQUIRED_LISTING_FIELDS
        - set(
            record.keys()
        )
    )

    if missing:
        errors.append(
            {
                "code":
                    "REQUIRED_FIELDS_MISSING",
                "fields":
                    missing,
            }
        )

    listing_id = str(
        record.get(
            "external_listing_id",
            ""
        )
    ).strip()

    if not listing_id:
        errors.append(
            {
                "code":
                    "EXTERNAL_LISTING_ID_EMPTY",
            }
        )

    property_name = str(
        record.get(
            "property_name",
            ""
        )
    ).strip()

    if not property_name:
        errors.append(
            {
                "code":
                    "PROPERTY_NAME_EMPTY",
            }
        )

    location = str(
        record.get(
            "location",
            ""
        )
    ).strip()

    if not location:
        errors.append(
            {
                "code":
                    "LOCATION_EMPTY",
            }
        )

    try:
        bedrooms = int(
            record.get(
                "bedrooms"
            )
        )

        if bedrooms < 0:
            raise ValueError()

    except Exception:
        errors.append(
            {
                "code":
                    "BEDROOMS_INVALID",
            }
        )

    try:
        monthly_rent = int(
            record.get(
                "monthly_rent"
            )
        )

        if monthly_rent <= 0:
            raise ValueError()

    except Exception:
        errors.append(
            {
                "code":
                    "MONTHLY_RENT_INVALID",
            }
        )

    currency = str(
        record.get(
            "currency",
            ""
        )
    ).strip().upper()

    if currency != "PHP":
        errors.append(
            {
                "code":
                    "CURRENCY_NOT_ALLOWED",
            }
        )

    verification_status = str(
        record.get(
            "verification_status",
            ""
        )
    ).strip().upper()

    if (
        verification_status
        not in
        ALLOWED_VERIFICATION_STATUS
    ):
        errors.append(
            {
                "code":
                    "PRODUCTION_AUTO_VERIFICATION_BLOCKED",
            }
        )

    return {
        "ok":
            len(errors) == 0,

        "errors":
            errors,
    }


def validate_production_listing_batch(
    records,
):
    if not isinstance(
        records,
        list,
    ):
        return {
            "ok": False,
            "record_count": 0,
            "valid_count": 0,
            "invalid_count": 0,
            "errors": [
                {
                    "code":
                        "BATCH_NOT_LIST",
                }
            ],
        }

    results = []

    for index, record in enumerate(
        records
    ):
        result = (
            validate_production_listing_record(
                record
            )
        )

        results.append(
            {
                "index":
                    index,
                **result,
            }
        )

    invalid = [
        item
        for item
        in results
        if not item.get(
            "ok"
        )
    ]

    return {
        "ok":
            len(invalid) == 0,

        "record_count":
            len(records),

        "valid_count":
            len(records)
            - len(invalid),

        "invalid_count":
            len(invalid),

        "results":
            results,
    }
