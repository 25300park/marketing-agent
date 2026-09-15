from copy import deepcopy
from datetime import datetime, timezone, timedelta

from executive_intelligence_freshness import (
    FRESHNESS_STATES,
    evaluate_freshness,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def main():
    ok(
        "EI_806_FRESHNESS_CONTRACT_PASS",
        FRESHNESS_STATES == (
            "FRESH",
            "STALE",
            "EXPIRED",
            "UNKNOWN",
        ),
    )

    now = datetime(
        2026,
        8,
        23,
        0,
        0,
        0,
        tzinfo=timezone.utc,
    )

    # ---------------------------------------------------------
    # FRESH
    # ---------------------------------------------------------

    fresh = evaluate_freshness(
        observed_at=(
            now - timedelta(hours=12)
        ).isoformat(),
        now=now,
        evidence_exists=True,
        lineage_status="VALID",
    )

    ok(
        "EI_806_FRESH_PASS",
        fresh == "FRESH",
    )

    # ---------------------------------------------------------
    # STALE
    # ---------------------------------------------------------

    stale = evaluate_freshness(
        observed_at=(
            now - timedelta(days=2)
        ).isoformat(),
        now=now,
        evidence_exists=True,
        lineage_status="VALID",
    )

    ok(
        "EI_806_STALE_PASS",
        stale == "STALE",
    )

    # ---------------------------------------------------------
    # EXPIRED
    # ---------------------------------------------------------

    expired = evaluate_freshness(
        observed_at=(
            now - timedelta(days=8)
        ).isoformat(),
        now=now,
        evidence_exists=True,
        lineage_status="VALID",
    )

    ok(
        "EI_806_EXPIRED_PASS",
        expired == "EXPIRED",
    )

    # ---------------------------------------------------------
    # Missing timestamp
    # ---------------------------------------------------------

    missing_timestamp = evaluate_freshness(
        observed_at=None,
        now=now,
        evidence_exists=True,
        lineage_status="VALID",
    )

    ok(
        "EI_806_MISSING_TIMESTAMP_UNKNOWN_PASS",
        missing_timestamp == "UNKNOWN",
    )

    # ---------------------------------------------------------
    # Invalid timestamp
    # ---------------------------------------------------------

    invalid_timestamp = evaluate_freshness(
        observed_at="INVALID_TIMESTAMP",
        now=now,
        evidence_exists=True,
        lineage_status="VALID",
    )

    ok(
        "EI_806_INVALID_TIMESTAMP_UNKNOWN_PASS",
        invalid_timestamp == "UNKNOWN",
    )

    # ---------------------------------------------------------
    # Future timestamp
    # ---------------------------------------------------------

    future = evaluate_freshness(
        observed_at=(
            now + timedelta(seconds=1)
        ).isoformat(),
        now=now,
        evidence_exists=True,
        lineage_status="VALID",
    )

    ok(
        "EI_806_FUTURE_TIMESTAMP_UNKNOWN_PASS",
        future == "UNKNOWN",
    )

    # ---------------------------------------------------------
    # Missing evidence
    # ---------------------------------------------------------

    missing_evidence = evaluate_freshness(
        observed_at=(
            now - timedelta(hours=1)
        ).isoformat(),
        now=now,
        evidence_exists=False,
        lineage_status="VALID",
    )

    ok(
        "EI_806_MISSING_EVIDENCE_UNKNOWN_PASS",
        missing_evidence == "UNKNOWN",
    )

    # ---------------------------------------------------------
    # Broken lineage
    # ---------------------------------------------------------

    broken_lineage = evaluate_freshness(
        observed_at=(
            now - timedelta(hours=1)
        ).isoformat(),
        now=now,
        evidence_exists=True,
        lineage_status="BROKEN",
    )

    ok(
        "EI_806_BROKEN_LINEAGE_UNKNOWN_PASS",
        broken_lineage == "UNKNOWN",
    )

    # ---------------------------------------------------------
    # Mismatch lineage
    # ---------------------------------------------------------

    mismatch_lineage = evaluate_freshness(
        observed_at=(
            now - timedelta(hours=1)
        ).isoformat(),
        now=now,
        evidence_exists=True,
        lineage_status="MISMATCH",
    )

    ok(
        "EI_806_MISMATCH_LINEAGE_UNKNOWN_PASS",
        mismatch_lineage == "UNKNOWN",
    )

    # ---------------------------------------------------------
    # Exact 24h boundary
    # ---------------------------------------------------------

    exact_24h = evaluate_freshness(
        observed_at=(
            now - timedelta(hours=24)
        ).isoformat(),
        now=now,
        evidence_exists=True,
        lineage_status="VALID",
    )

    after_24h = evaluate_freshness(
        observed_at=(
            now - timedelta(hours=24, seconds=1)
        ).isoformat(),
        now=now,
        evidence_exists=True,
        lineage_status="VALID",
    )

    ok(
        "EI_806_EXACT_24H_BOUNDARY_PASS",
        exact_24h == "FRESH"
        and after_24h == "STALE",
    )

    # ---------------------------------------------------------
    # Exact 7d boundary
    # ---------------------------------------------------------

    exact_7d = evaluate_freshness(
        observed_at=(
            now - timedelta(days=7)
        ).isoformat(),
        now=now,
        evidence_exists=True,
        lineage_status="VALID",
    )

    after_7d = evaluate_freshness(
        observed_at=(
            now - timedelta(days=7, seconds=1)
        ).isoformat(),
        now=now,
        evidence_exists=True,
        lineage_status="VALID",
    )

    ok(
        "EI_806_EXACT_7D_BOUNDARY_PASS",
        exact_7d == "STALE"
        and after_7d == "EXPIRED",
    )

    # ---------------------------------------------------------
    # Deterministic result
    # ---------------------------------------------------------

    args = {
        "observed_at": (
            now - timedelta(hours=6)
        ).isoformat(),
        "now": now,
        "evidence_exists": True,
        "lineage_status": "VALID",
    }

    result_a = evaluate_freshness(**args)
    result_b = evaluate_freshness(**args)

    ok(
        "EI_806_DETERMINISTIC_FRESHNESS_PASS",
        result_a == result_b == "FRESH",
    )

    # ---------------------------------------------------------
    # Input immutability
    # ---------------------------------------------------------

    payload = {
        "observed_at": (
            now - timedelta(hours=6)
        ).isoformat(),
        "now": now,
        "evidence_exists": True,
        "lineage_status": "VALID",
    }

    original = deepcopy(payload)

    evaluate_freshness(**payload)

    ok(
        "EI_806_INPUT_IMMUTABILITY_PASS",
        payload == original,
    )

    # ---------------------------------------------------------
    # No synthetic refresh
    # ---------------------------------------------------------

    unknown_again = evaluate_freshness(
        observed_at=None,
        now=now,
        evidence_exists=True,
        lineage_status="VALID",
    )

    ok(
        "EI_806_NO_SYNTHETIC_REFRESH_PASS",
        unknown_again == "UNKNOWN",
    )

    print("EI_806_FRESHNESS_GATE_PASS = True")


if __name__ == "__main__":
    main()
