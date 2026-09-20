import hashlib
import json
from datetime import datetime, timezone

from src.foundations.live_outcome_contracts import (
    METRICS,
    SECRET_FIELDS,
)


METRIC_ALIASES = {
    "cost": "spend",
}

CANONICAL_METRICS = tuple(
    dict.fromkeys(
        tuple(METRICS)
        + (
            "impressions",
            "reach",
            "views",
            "engagements",
            "clicks",
            "watch_time",
            "inquiries",
            "leads",
            "qualified_leads",
            "appointments",
            "conversions",
            "spend",
            "revenue",
        )
    )
)


def canonical_metric_name(name):
    key = str(name or "").strip().lower()
    return METRIC_ALIASES.get(
        key,
        key,
    )


def canonicalize_raw_metrics(raw):
    if not isinstance(raw, dict):
        raise ValueError(
            "RAW_METRICS_INVALID"
        )

    output = {}

    for name, value in raw.items():
        canonical = canonical_metric_name(
            name
        )

        if canonical not in CANONICAL_METRICS:
            raise ValueError(
                "UNKNOWN_METRIC:"
                + canonical
            )

        if (
            canonical in output
            and output[canonical] != value
        ):
            raise ValueError(
                "METRIC_ALIAS_CONFLICT:"
                + canonical
            )

        output[canonical] = value

    return output


def canonicalize_support(support):
    if support is None:
        return None

    output = set()

    for name in support:
        canonical = canonical_metric_name(
            name
        )

        if canonical not in CANONICAL_METRICS:
            raise ValueError(
                "UNKNOWN_SUPPORTED_METRIC:"
                + canonical
            )

        output.add(canonical)

    return output


def normalize_metrics(
    raw,
    support=None,
    provenance="DIRECT_PROVIDER",
):
    canonical_raw = canonicalize_raw_metrics(
        raw
    )

    canonical_support = (
        canonicalize_support(
            support
        )
        if support is not None
        else set(canonical_raw)
    )

    out = {}

    for name in CANONICAL_METRICS:
        if name not in canonical_support:
            out[name] = {
                "value": None,
                "state": "NOT_SUPPORTED",
                "provenance": provenance,
            }

        elif (
            name not in canonical_raw
            or canonical_raw.get(name)
            is None
        ):
            out[name] = {
                "value": None,
                "state": "UNAVAILABLE",
                "provenance": provenance,
            }

        else:
            value = canonical_raw[name]

            valid = (
                isinstance(
                    value,
                    (int, float),
                )
                and not isinstance(
                    value,
                    bool,
                )
                and value >= 0
            )

            out[name] = {
                "value":
                    value
                    if valid
                    else None,
                "state":
                    "AVAILABLE"
                    if valid
                    else "INVALID",
                "provenance":
                    provenance,
            }

    return out


def parse_observed_at(
    observed_at,
):
    text = str(
        observed_at
        or ""
    ).strip()

    if not text:
        raise ValueError(
            "OBSERVED_AT_REQUIRED"
        )

    try:
        dt = datetime.fromisoformat(
            text.replace(
                "Z",
                "+00:00",
            )
        )
    except ValueError as exc:
        raise ValueError(
            "OBSERVED_AT_INVALID"
        ) from exc

    if dt.tzinfo is None:
        raise ValueError(
            "OBSERVED_AT_TIMEZONE_REQUIRED"
        )

    return dt.astimezone(
        timezone.utc
    )


def validate_observed_at(
    observed_at,
    *,
    now=None,
    future_tolerance_seconds=300,
):
    dt = parse_observed_at(
        observed_at
    )

    current = (
        now
        or datetime.now(
            timezone.utc
        )
    ).astimezone(
        timezone.utc
    )

    if (
        dt - current
    ).total_seconds() > int(
        future_tolerance_seconds
    ):
        raise ValueError(
            "OBSERVED_AT_IN_FUTURE"
        )

    return dt


def freshness(
    observed_at,
    now=None,
    fresh_seconds=21600,
    aging_seconds=86400,
):
    current = (
        now
        or datetime.now(
            timezone.utc
        )
    ).astimezone(
        timezone.utc
    )

    dt = validate_observed_at(
        observed_at,
        now=current,
    )

    age = max(
        0,
        (
            current - dt
        ).total_seconds(),
    )

    return (
        "FRESH"
        if age < fresh_seconds
        else (
            "AGING"
            if age < aging_seconds
            else "STALE"
        )
    )


def fingerprint(
    provider,
    provider_object_id,
    window_start,
    window_end,
    source_reference,
    *,
    campaign_id=None,
    content_id=None,
    content_version=None,
    observed_at=None,
    metric_payload=None,
):
    payload = {
        "provider":
            str(
                provider
                or ""
            ).upper(),
        "provider_object_id":
            str(
                provider_object_id
                or ""
            ),
        "campaign_id":
            str(
                campaign_id
                or ""
            ),
        "content_id":
            str(
                content_id
                or ""
            ),
        "content_version":
            str(
                content_version
                or ""
            ),
        "observed_at":
            str(
                observed_at
                or ""
            ),
        "window_start":
            str(
                window_start
                or ""
            ),
        "window_end":
            str(
                window_end
                or ""
            ),
        "source_reference":
            str(
                source_reference
                or ""
            ),
        "metric_payload":
            metric_payload
            or {},
    }

    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
    ).encode(
        "utf-8"
    )

    return hashlib.sha256(
        encoded
    ).hexdigest()


def payload_hash(value):
    encoded = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
    ).encode(
        "utf-8"
    )

    return hashlib.sha256(
        encoded
    ).hexdigest()


def secret_safe(value):
    text = json.dumps(
        value,
        sort_keys=True,
    ).lower()

    return not any(
        str(key).lower()
        in text
        for key
        in SECRET_FIELDS
    )
