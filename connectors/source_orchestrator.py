"""
Phase 1-N-9 / Phase 1-P-7
Multi-Source Production Orchestration Safety

Rules:
- Execute sources independently.
- One source failure must not stop another source.
- Health is recorded per source.
- No automatic VERIFIED promotion.
"""

import os
import uuid

from memory_store import memory_store

from connectors.google_sheets_scheduler import (
    run_google_sheets_ingestion_once,
)

from connectors.rest_api_connector import (
    get_rest_api_config,
    build_rest_api_connector_result,
)

from connectors.source_health import (
    record_source_success,
    record_source_failure,
)

from connectors.source_runtime_guard import (
    check_source_runtime_permission,
    record_runtime_source_success,
    record_runtime_source_failure,
)

from gemini_bridge import (
    execute_connector_batch_safely,
)


GOOGLE_SOURCE_ID = (
    "SOURCE_GOOGLE_SHEETS"
)

REST_SOURCE_ID = (
    "SOURCE_REST_API"
)


def run_google_source():

    permission = (
        check_source_runtime_permission(
            GOOGLE_SOURCE_ID
        )
    )

    if not permission.get(
        "allowed"
    ):

        return {
            "ok": False,
            "skipped": True,
            "source_id":
                GOOGLE_SOURCE_ID,
            "skip_reason":
                permission.get(
                    "reason"
                ),
            "retry_after_seconds":
                permission.get(
                    "retry_after_seconds"
                ),
            "circuit_state":
                permission.get(
                    "circuit_state"
                ),
            "auto_verified":
                False,
        }

    try:

        result = (
            run_google_sheets_ingestion_once()
        )

        if result.get("ok") is True:

            record_source_success(
                GOOGLE_SOURCE_ID
            )

            record_runtime_source_success(
                GOOGLE_SOURCE_ID
            )

        else:

            error = result.get(
                "failure",
                "GOOGLE_SOURCE_FAILED"
            )

            record_source_failure(
                GOOGLE_SOURCE_ID,
                error,
            )

            record_runtime_source_failure(
                GOOGLE_SOURCE_ID,
                error,
            )

        return result

    except Exception as exc:

        record_source_failure(
            GOOGLE_SOURCE_ID,
            str(exc),
        )

        record_runtime_source_failure(
            GOOGLE_SOURCE_ID,
            str(exc),
        )

        return {
            "ok": False,
            "source_id":
                GOOGLE_SOURCE_ID,
            "error":
                str(exc),
            "auto_verified":
                False,
        }


def run_rest_source():

    config = (
        get_rest_api_config()
    )

    connector_id = (
        config[
            "connector_id"
        ]
    )

    source_id = (
        config[
            "source_id"
        ]
    )

    permission = (
        check_source_runtime_permission(
            source_id
        )
    )

    if not permission.get(
        "allowed"
    ):

        return {
            "ok": False,
            "skipped": True,
            "source_id":
                source_id,
            "skip_reason":
                permission.get(
                    "reason"
                ),
            "retry_after_seconds":
                permission.get(
                    "retry_after_seconds"
                ),
            "circuit_state":
                permission.get(
                    "circuit_state"
                ),
            "auto_verified":
                False,
        }

    try:

        def connector_callable():

            return (
                build_rest_api_connector_result(
                    connector_id=
                        connector_id,
                    source_id=
                        source_id,
                    config=
                        config,
                )
            )

        result = (
            execute_connector_batch_safely(
                connector_id=
                    connector_id,
                source_id=
                    source_id,
                connector_callable=
                    connector_callable,
            )
        )

        if result.get("ok") is True:

            record_source_success(
                source_id
            )

            record_runtime_source_success(
                source_id
            )

        else:

            error = result.get(
                "failure",
                "REST_SOURCE_FAILED"
            )

            record_source_failure(
                source_id,
                error,
            )

            record_runtime_source_failure(
                source_id,
                error,
            )

        return result

    except Exception as exc:

        record_source_failure(
            source_id,
            str(exc),
        )

        record_runtime_source_failure(
            source_id,
            str(exc),
        )

        return {
            "ok": False,
            "source_id":
                source_id,
            "error":
                str(exc),
            "auto_verified":
                False,
        }


def run_multi_source_once(
    run_google=True,
    run_rest=True,
    trigger_type="MANUAL",
    owner_id="",
):
    run_id = (
        "ORCH:"
        + uuid.uuid4().hex
    )

    memory_store.start_orchestrator_run(
        run_id=run_id,
        trigger_type=trigger_type,
        owner_id=owner_id,
    )

    results = {}

    try:

        if run_google:
            results[
                "google_sheets"
            ] = run_google_source()

        if run_rest:
            results[
                "rest_api"
            ] = run_rest_source()

        successful = sum(
            1
            for value
            in results.values()
            if value.get(
                "ok"
            ) is True
            and
            value.get(
                "skipped"
            ) is not True
        )

        skipped = sum(
            1
            for value
            in results.values()
            if value.get(
                "skipped"
            ) is True
        )

        failed = (
            len(results)
            - successful
            - skipped
        )

        if (
            len(results) > 0
            and
            skipped == len(results)
        ):
            run_status = "SKIPPED"

        elif failed > 0 and successful > 0:
            run_status = "PARTIAL"

        elif failed > 0:
            run_status = "FAILED"

        else:
            run_status = "SUCCESS"

        response = {
            "ok":
                failed == 0,

            "run_id":
                run_id,

            "run_status":
                run_status,

            "partial_success":
                (
                    successful > 0
                    and
                    failed > 0
                ),

            "source_count":
                len(results),

            "successful_sources":
                successful,

            "failed_sources":
                failed,

            "skipped_sources":
                skipped,

            "results":
                results,

            "auto_verified":
                False,
        }

        memory_store.finish_orchestrator_run(
            run_id=run_id,
            status=run_status,
            source_count=len(results),
            successful_sources=successful,
            failed_sources=failed,
            skipped_sources=skipped,
            auto_verified=False,
            results=results,
        )

        return response

    except Exception as exc:

        memory_store.finish_orchestrator_run(
            run_id=run_id,
            status="FAILED",
            source_count=len(results),
            successful_sources=0,
            failed_sources=max(
                1,
                len(results),
            ),
            skipped_sources=0,
            auto_verified=False,
            results=results,
            error=str(exc),
        )

        raise

