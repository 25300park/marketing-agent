"""
Phase 1-N-4
Source Priority / Trust Policy

Important:
- Priority is advisory for conflict resolution.
- Priority must never auto-promote a fact to VERIFIED.
- Human verification remains mandatory where required.
"""

TRUST_LEVEL_PRIORITY = {
    "TRUSTED_SOURCE": 300,
    "PROVIDED": 200,
    "UNTRUSTED": 100,
}


SOURCE_TYPE_PRIORITY = {
    "INTERNAL_DB": 800,
    "INTERNAL_SYSTEM": 700,
    "PARTNER": 600,
    "API": 500,
    "GOOGLE_SHEET": 400,
    "FILE": 300,
    "PUBLIC_WEB": 200,

    # Human authority path.
    # Never use as automatic machine merge winner.
    "CEO_MANUAL": 0,
}


def get_source_priority(
    source,
):
    if not isinstance(source, dict):
        raise ValueError(
            "SOURCE_PRIORITY_INPUT_INVALID"
        )

    source_type = str(
        source.get(
            "source_type",
            ""
        )
    ).strip()

    trust_level = str(
        source.get(
            "trust_level",
            ""
        )
    ).strip()

    enabled = source.get(
        "enabled"
    )

    if enabled is not True:
        return {
            "eligible": False,
            "reason":
                "SOURCE_DISABLED",
            "trust_score": 0,
            "type_score": 0,
            "total_score": 0,
        }

    if trust_level not in (
        TRUST_LEVEL_PRIORITY
    ):
        raise ValueError(
            "UNKNOWN_TRUST_LEVEL"
        )

    if source_type not in (
        SOURCE_TYPE_PRIORITY
    ):
        raise ValueError(
            "UNKNOWN_SOURCE_TYPE"
        )

    if source_type == "CEO_MANUAL":
        return {
            "eligible": False,
            "reason":
                "HUMAN_AUTHORITY_PATH",
            "trust_score":
                TRUST_LEVEL_PRIORITY[
                    trust_level
                ],
            "type_score": 0,
            "total_score": 0,
        }

    trust_score = (
        TRUST_LEVEL_PRIORITY[
            trust_level
        ]
    )

    type_score = (
        SOURCE_TYPE_PRIORITY[
            source_type
        ]
    )

    return {
        "eligible": True,
        "reason": "ELIGIBLE",
        "trust_score":
            trust_score,
        "type_score":
            type_score,
        "total_score":
            trust_score * 1000
            + type_score,
    }


def compare_sources(
    source_a,
    source_b,
):
    a = get_source_priority(
        source_a
    )

    b = get_source_priority(
        source_b
    )

    if (
        not a["eligible"]
        and not b["eligible"]
    ):
        return {
            "winner": None,
            "reason":
                "NO_ELIGIBLE_SOURCE",
            "a": a,
            "b": b,
        }

    if not a["eligible"]:
        return {
            "winner": "B",
            "reason":
                "SOURCE_A_INELIGIBLE",
            "a": a,
            "b": b,
        }

    if not b["eligible"]:
        return {
            "winner": "A",
            "reason":
                "SOURCE_B_INELIGIBLE",
            "a": a,
            "b": b,
        }

    if (
        a["total_score"]
        >
        b["total_score"]
    ):
        winner = "A"

    elif (
        b["total_score"]
        >
        a["total_score"]
    ):
        winner = "B"

    else:
        winner = None

    return {
        "winner": winner,
        "reason":
            (
                "PRIORITY_MATCH"
                if winner is None
                else
                "SOURCE_PRIORITY"
            ),
        "a": a,
        "b": b,
    }


def assert_no_auto_verification(
    verification_status,
):
    if verification_status == "VERIFIED":
        raise ValueError(
            "SOURCE_PRIORITY_CANNOT_AUTO_VERIFY"
        )

    return True
