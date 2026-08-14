"""
Phase 1-N-6
Multi-Source Verification Workflow

Rules:
- Multiple sources do NOT automatically create VERIFIED facts.
- Duplicate agreement is supporting evidence only.
- Conflict requires explicit human resolution.
- VERIFIED always requires verified_by.
"""

from connectors.source_conflict_detector import (
    detect_cross_source_relationship,
)

from connectors.source_trust_policy import (
    compare_sources,
)


def evaluate_multi_source_evidence(
    record_a,
    source_a,
    record_b,
    source_b,
):
    relationship = (
        detect_cross_source_relationship(
            record_a,
            record_b,
        )
    )

    priority = compare_sources(
        source_a,
        source_b,
    )

    relation = relationship[
        "relationship"
    ]

    if relation == "DUPLICATE":
        recommendation = (
            "HUMAN_VERIFY_RECOMMENDED"
        )

    elif relation == "CONFLICT":
        recommendation = (
            "HUMAN_CONFLICT_RESOLUTION_REQUIRED"
        )

    else:
        recommendation = (
            "SEPARATE_FACT_CANDIDATES"
        )

    return {
        "relationship":
            relation,
        "conflicts":
            relationship.get(
                "conflicts",
                {},
            ),
        "priority_winner":
            priority.get(
                "winner"
            ),
        "recommendation":
            recommendation,
        "auto_verified":
            False,
        "human_verification_required":
            (
                relation
                in {
                    "DUPLICATE",
                    "CONFLICT",
                }
            ),
    }


def authorize_multi_source_verification(
    evaluation,
    verified_by,
    resolution_note="",
):
    if not isinstance(
        evaluation,
        dict
    ):
        raise ValueError(
            "MULTI_SOURCE_EVALUATION_INVALID"
        )

    verified_by = str(
        verified_by or ""
    ).strip()

    if not verified_by:
        raise ValueError(
            "MULTI_SOURCE_VERIFIER_REQUIRED"
        )

    relationship = (
        evaluation.get(
            "relationship"
        )
    )

    if relationship not in {
        "DUPLICATE",
        "CONFLICT",
    }:
        raise ValueError(
            "MULTI_SOURCE_VERIFICATION_NOT_APPLICABLE"
        )

    if (
        relationship == "CONFLICT"
        and not str(
            resolution_note or ""
        ).strip()
    ):
        raise ValueError(
            "CONFLICT_RESOLUTION_NOTE_REQUIRED"
        )

    return {
        "authorized":
            True,
        "verified_by":
            verified_by,
        "relationship":
            relationship,
        "resolution_note":
            str(
                resolution_note or ""
            ).strip(),
        "verification_status":
            "VERIFIED",
        "automatic":
            False,
    }
