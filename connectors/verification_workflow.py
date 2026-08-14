"""
Phase 1-M-7
Human Verification Workflow

Rules:
- Raw ingestion never becomes VERIFIED automatically.
- Existing fact versions are immutable.
- Verification creates a new fact version.
- VERIFIED requires explicit human verifier.
"""

from gemini_bridge import (
    create_fact_from_raw_ingestion,
)

from memory_store import (
    memory_store,
)


def create_provided_fact_candidate(
    ingestion_id,
    fact_id,
    fact_key,
    fact_value,
    version=1,
):
    """
    Raw ingestion -> PROVIDED Fact candidate.
    """

    fact = create_fact_from_raw_ingestion(
        ingestion_id=ingestion_id,
        fact_id=fact_id,
        fact_key=fact_key,
        fact_value=fact_value,
        version=version,
        verification_status="PROVIDED",
        verified_by="",
        verification_note="",
    )

    db_id = memory_store.add_fact_version(
        fact
    )

    provenance = (
        memory_store.bind_raw_ingestion_to_fact(
            ingestion_id=ingestion_id,
            fact_id=fact_id,
            fact_version=version,
            verification_status="PROVIDED",
            verified_by="",
            verification_note="",
        )
    )

    return {
        "ok": True,
        "fact_db_id": db_id,
        "fact": fact,
        "provenance": provenance,
    }


def verify_fact_from_raw_ingestion(
    ingestion_id,
    fact_id,
    base_version,
    verified_by,
    verification_note="",
):
    """
    Explicit human verification.

    Creates:
      previous version -> SUPERSEDED
      new version      -> VERIFIED / CURRENT
    """

    verified_by = str(
        verified_by or ""
    ).strip()

    if not verified_by:
        raise ValueError(
            "VERIFIED_FACT_REQUIRES_VERIFIER"
        )

    base_version = int(
        base_version
    )

    current = memory_store.get_fact_version(
        fact_id,
        base_version,
    )

    if current is None:
        raise ValueError(
            "FACT_BASE_VERSION_NOT_FOUND"
        )

    base_check = (
        memory_store.validate_fact_base_version(
            fact_id,
            base_version,
        )
    )

    if base_check.get(
        "is_stale"
    ):
        raise ValueError(
            "STALE_FACT_BASE_VERSION"
        )

    new_version = (
        base_version + 1
    )

    verified_fact = (
        create_fact_from_raw_ingestion(
            ingestion_id=ingestion_id,
            fact_id=fact_id,
            fact_key=current[
                "fact_key"
            ],
            fact_value=current[
                "fact_value"
            ],
            version=new_version,
            verification_status="VERIFIED",
            verified_by=verified_by,
            verification_note=
                verification_note,
        )
    )

    db_id = (
        memory_store.add_fact_version_as_current(
            verified_fact,
            base_version=
                base_version,
        )
    )

    provenance = (
        memory_store.bind_raw_ingestion_to_fact(
            ingestion_id=
                ingestion_id,
            fact_id=
                fact_id,
            fact_version=
                new_version,
            verification_status=
                "VERIFIED",
            verified_by=
                verified_by,
            verification_note=
                verification_note,
        )
    )

    return {
        "ok": True,
        "fact_db_id": db_id,
        "fact": verified_fact,
        "provenance": provenance,
        "base_version":
            base_version,
        "verified_version":
            new_version,
    }
