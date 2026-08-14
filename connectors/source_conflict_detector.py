"""
Phase 1-N-5
Cross-source Duplicate / Conflict Detection

Rules:
- Does not merge records.
- Does not create VERIFIED facts.
- Only classifies relationship between canonical records.
"""

import hashlib
import json


IDENTITY_FIELDS = (
    "property_name",
    "location",
    "bedrooms",
)

COMPARABLE_FIELDS = (
    "monthly_rent",
    "currency",
)


def _normalize_text(value):
    return " ".join(
        str(value or "")
        .strip()
        .lower()
        .split()
    )


def create_listing_identity_key(
    payload,
):
    if not isinstance(payload, dict):
        raise ValueError(
            "LISTING_PAYLOAD_INVALID"
        )

    property_name = _normalize_text(
        payload.get(
            "property_name"
        )
    )

    location = _normalize_text(
        payload.get(
            "location"
        )
    )

    bedrooms = payload.get(
        "bedrooms"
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
            bedrooms
        )
    except Exception:
        raise ValueError(
            "BEDROOMS_INVALID"
        )

    canonical = {
        "property_name":
            property_name,
        "location":
            location,
        "bedrooms":
            bedrooms,
    }

    serialized = json.dumps(
        canonical,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(
        serialized.encode(
            "utf-8"
        )
    ).hexdigest()


def compare_listing_records(
    payload_a,
    payload_b,
):
    key_a = (
        create_listing_identity_key(
            payload_a
        )
    )

    key_b = (
        create_listing_identity_key(
            payload_b
        )
    )

    if key_a != key_b:
        return {
            "relationship":
                "DISTINCT",
            "identity_match":
                False,
            "conflicts": {},
            "identity_key_a":
                key_a,
            "identity_key_b":
                key_b,
        }

    conflicts = {}

    for field in COMPARABLE_FIELDS:
        a = payload_a.get(
            field
        )

        b = payload_b.get(
            field
        )

        if a != b:
            conflicts[field] = {
                "a": a,
                "b": b,
            }

    if conflicts:
        relationship = (
            "CONFLICT"
        )
    else:
        relationship = (
            "DUPLICATE"
        )

    return {
        "relationship":
            relationship,
        "identity_match":
            True,
        "conflicts":
            conflicts,
        "identity_key_a":
            key_a,
        "identity_key_b":
            key_b,
    }


def detect_cross_source_relationship(
    record_a,
    record_b,
):
    if not isinstance(
        record_a,
        dict
    ):
        raise ValueError(
            "RECORD_A_INVALID"
        )

    if not isinstance(
        record_b,
        dict
    ):
        raise ValueError(
            "RECORD_B_INVALID"
        )

    source_a = str(
        record_a.get(
            "source_id",
            ""
        )
    ).strip()

    source_b = str(
        record_b.get(
            "source_id",
            ""
        )
    ).strip()

    if not source_a:
        raise ValueError(
            "SOURCE_A_REQUIRED"
        )

    if not source_b:
        raise ValueError(
            "SOURCE_B_REQUIRED"
        )

    if source_a == source_b:
        raise ValueError(
            "CROSS_SOURCE_REQUIRED"
        )

    payload_a = record_a.get(
        "payload"
    )

    payload_b = record_b.get(
        "payload"
    )

    result = (
        compare_listing_records(
            payload_a,
            payload_b,
        )
    )

    result.update(
        {
            "source_a":
                source_a,
            "source_b":
                source_b,
            "auto_merge":
                False,
            "auto_verified":
                False,
        }
    )

    return result
