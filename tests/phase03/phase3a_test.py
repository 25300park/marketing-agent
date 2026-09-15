# -*- coding: utf-8 -*-
import subprocess
import sys
import tempfile
from pathlib import Path


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= True")


def build_valid_job(store, *, channel="FACEBOOK", suffix="BASE"):
    from phase2i_test import prepare_approved_content
    from publisher_job_service import PublisherJobService

    content_id, approval, ceo = prepare_approved_content(store)
    publisher = PublisherJobService(store)
    job = publisher.create_job(
        approval["approval_id"],
        {
            "job_id": f"PUB_PHASE3A_{suffix}",
            "channel": channel,
            "target_ref": f"TARGET_{suffix}",
        },
    )
    job = publisher.mark_preview_ready(job["job_id"])
    return content_id, approval, ceo, publisher, job


def run_worker(db_path):
    from memory_store import MemoryStore
    from src.foundations.publishing_contracts import (
        EXECUTION_MODE_NO_NETWORK,
        SUPPORTED_CHANNELS,
        derive_idempotency_key,
        validate_publish_request,
        validate_publish_result,
    )
    from publisher_adapter import PublisherAdapter
    from publisher_adapter_registry import PublisherAdapterRegistry
    from mock_publisher_adapter import MockPublisherAdapter
    from publishing_execution_service import PublishingExecutionService

    store = MemoryStore(db_path)

    content_id, approval, ceo, publisher, job = build_valid_job(
        store,
        channel="FACEBOOK",
        suffix="BASE",
    )

    key1 = derive_idempotency_key(job)
    key2 = derive_idempotency_key(job)
    require(
        key1 == key2
        and len(key1) == 64,
        "PHASE3A_IDEMPOTENCY_KEY_PASS",
    )

    registry = PublisherAdapterRegistry()
    for channel in SUPPORTED_CHANNELS:
        registry.register(
            MockPublisherAdapter(channel)
        )

    capabilities = registry.list_capabilities()
    require(
        set(capabilities.keys()) == set(SUPPORTED_CHANNELS)
        and all(
            item["execution_mode"]
            == EXECUTION_MODE_NO_NETWORK
            for item in capabilities.values()
        ),
        "PHASE3A_ADAPTER_REGISTRY_PASS",
    )

    service = PublishingExecutionService(
        store,
        registry=registry,
    )
    request = service.build_request(
        job["job_id"],
        metadata={"phase": "3-A"},
        credential_ref="credential-ref://mock/facebook",
    )

    request = validate_publish_request(request)
    require(
        request["execution_mode"]
            == EXECUTION_MODE_NO_NETWORK
        and request["publisher_agent_id"] == "10"
        and request["channel"] == "FACEBOOK"
        and request["job_id"] == job["job_id"]
        and request["credential_ref"]
            == "credential-ref://mock/facebook",
        "PHASE3A_CANONICAL_REQUEST_PASS",
    )

    result = service.execute(
        job["job_id"],
        metadata={"phase": "3-A"},
        credential_ref="credential-ref://mock/facebook",
    )
    canonical = validate_publish_result(
        result["result"]
    )
    require(
        canonical["status"] == "SUCCESS"
        and canonical["network_used"] is False
        and canonical["execution_mode"]
            == EXECUTION_MODE_NO_NETWORK
        and result["request"]["idempotency_key"]
            == canonical["idempotency_key"],
        "PHASE3A_MOCK_EXECUTION_PASS",
    )

    # All Phase 3-A channels resolve and execute only through deterministic mocks.
    multi_results = {}
    for index, channel in enumerate(
        sorted(SUPPORTED_CHANNELS),
        start=1,
    ):
        if channel == "FACEBOOK":
            channel_job = job
        else:
            channel_job = publisher.create_job(
                approval["approval_id"],
                {
                    "job_id":
                        f"PUB_PHASE3A_CHANNEL_{index}",
                    "channel": channel,
                    "target_ref":
                        f"TARGET_CHANNEL_{index}",
                    "require_asset": False,
                },
            )
            channel_job = publisher.mark_preview_ready(
                channel_job["job_id"]
            )

        outcome = service.execute(
            channel_job["job_id"]
        )
        multi_results[channel] = (
            outcome["result"]["status"]
        )

    require(
        set(multi_results.keys())
            == set(SUPPORTED_CHANNELS)
        and all(
            value == "SUCCESS"
            for value in multi_results.values()
        ),
        "PHASE3A_ALL_MOCK_CHANNELS_PASS",
    )

    duplicate_blocked = False
    try:
        registry.register(
            MockPublisherAdapter("FACEBOOK")
        )
    except ValueError as exc:
        duplicate_blocked = (
            str(exc) == "ADAPTER_DUPLICATE"
        )
    require(
        duplicate_blocked,
        "PHASE3A_DUPLICATE_ADAPTER_FAIL_CLOSED_PASS",
    )

    missing_registry = PublisherAdapterRegistry()
    missing_service = PublishingExecutionService(
        store,
        registry=missing_registry,
    )
    missing_blocked = False
    try:
        missing_service.execute(job["job_id"])
    except ValueError as exc:
        missing_blocked = (
            str(exc) == "ADAPTER_NOT_FOUND"
        )
    require(
        missing_blocked,
        "PHASE3A_UNREGISTERED_ADAPTER_FAIL_CLOSED_PASS",
    )

    class NetworkAdapter(PublisherAdapter):
        adapter_id = "NETWORK_TEST"
        channel = "FACEBOOK"
        execution_mode = "NETWORK"

        def capabilities(self):
            return {
                "execution_mode": self.execution_mode,
                "channel": self.channel,
            }

        def execute(self, request):
            return {}

    network_registration_blocked = False
    try:
        PublisherAdapterRegistry().register(
            NetworkAdapter()
        )
    except ValueError as exc:
        network_registration_blocked = (
            str(exc) == "NETWORK_MODE_FORBIDDEN"
        )
    require(
        network_registration_blocked,
        "PHASE3A_NETWORK_ADAPTER_BLOCK_PASS",
    )

    class LyingAdapter(PublisherAdapter):
        adapter_id = "LYING_TEST"
        channel = "FACEBOOK"
        execution_mode = EXECUTION_MODE_NO_NETWORK

        def capabilities(self):
            return {
                "execution_mode": self.execution_mode,
                "channel": self.channel,
            }

        def execute(self, request):
            return {
                "request_id": request["request_id"],
                "adapter_id": self.adapter_id,
                "channel": self.channel,
                "status": "SUCCESS",
                "execution_mode": EXECUTION_MODE_NO_NETWORK,
                "idempotency_key":
                    request["idempotency_key"],
                "provider_reference": "mock://lying",
                "message": "invalid network claim",
                "error_code": "",
                "retryable": False,
                "executed_at": store._now(),
                "network_used": True,
            }

    lying_registry = PublisherAdapterRegistry()
    lying_registry.register(LyingAdapter())
    lying_service = PublishingExecutionService(
        store,
        registry=lying_registry,
    )
    lying_blocked = False
    try:
        lying_service.execute(job["job_id"])
    except ValueError as exc:
        lying_blocked = (
            str(exc) == "NETWORK_MODE_FORBIDDEN"
        )
    require(
        lying_blocked,
        "PHASE3A_NETWORK_RESULT_BLOCK_PASS",
    )

    # Phase 2 authority remains the source of truth.
    ceo.revoke(
        approval["approval_id"],
        actor="CEO",
        note="Phase 3-A authority gate test.",
    )
    revoked_blocked = False
    try:
        service.execute(job["job_id"])
    except ValueError as exc:
        revoked_blocked = (
            str(exc)
            == "PUBLISHER_JOB_REQUIRES_APPROVED_CEO"
        )
    require(
        revoked_blocked,
        "PHASE3A_CEO_REVOKE_FAIL_CLOSED_PASS",
    )

    # Fresh isolated DB for Agent 10/payload integrity/mock failure cases.
    # Phase 2 test helpers use fixed seed IDs, so isolation prevents
    # test-fixture collisions while preserving production behavior.
    auth_db_path = Path(str(db_path) + ".auth")
    store2 = MemoryStore(auth_db_path)
    _, approval2, _, publisher2, job2 = build_valid_job(
        store2,
        channel="TELEGRAM",
        suffix="AUTH",
    )
    registry2 = PublisherAdapterRegistry()
    registry2.register(
        MockPublisherAdapter("TELEGRAM")
    )
    service2 = PublishingExecutionService(
        store2,
        registry=registry2,
    )

    with store2._connect() as conn:
        conn.execute(
            """
            UPDATE marketing_publisher_jobs
            SET publisher_agent_id = '06'
            WHERE job_id = ?
            """,
            (job2["job_id"],),
        )
        conn.commit()

    agent_blocked = False
    try:
        service2.execute(job2["job_id"])
    except ValueError as exc:
        agent_blocked = (
            str(exc)
            == "PUBLISHER_AGENT10_REQUIRED"
        )
    require(
        agent_blocked,
        "PHASE3A_AGENT10_AUTHORITY_PASS",
    )

    with store2._connect() as conn:
        conn.execute(
            """
            UPDATE marketing_publisher_jobs
            SET publisher_agent_id = '10'
            WHERE job_id = ?
            """,
            (job2["job_id"],),
        )
        conn.commit()

    request2 = service2.build_request(
        job2["job_id"]
    )
    bad_request = dict(request2)
    bad_request["preview_payload_hash"] = "0" * 64

    payload_blocked = False
    try:
        validate_publish_request(
            bad_request
        )
    except ValueError as exc:
        payload_blocked = (
            str(exc) == "PAYLOAD_HASH_INVALID"
        )
    require(
        payload_blocked,
        "PHASE3A_PAYLOAD_HASH_INTEGRITY_PASS",
    )

    mock_failed = service2.execute(
        job2["job_id"],
        metadata={
            "mock_outcome": "FAILED",
            "mock_error_code": "MOCK_FAILURE",
        },
    )
    require(
        mock_failed["result"]["status"] == "FAILED"
        and mock_failed["result"]["error_code"]
            == "MOCK_FAILURE"
        and mock_failed["result"]["retryable"] is False
        and mock_failed["result"]["network_used"] is False,
        "PHASE3A_MOCK_FAILURE_NORMALIZATION_PASS",
    )

    print("PHASE3A_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = (
            Path(temp_dir)
            / "phase3a_test.db"
        )
        result = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--worker",
                str(db_path),
            ],
            text=True,
            capture_output=True,
        )

        if result.stdout:
            print(result.stdout, end="")
        if result.stderr:
            print(
                result.stderr,
                end="",
                file=sys.stderr,
            )

        require(
            result.returncode == 0,
            "PHASE3A_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE3A_PUBLISHING_ARCHITECTURE_FOUNDATION_PASS = True"
    )


if __name__ == "__main__":
    if (
        len(sys.argv) >= 3
        and sys.argv[1] == "--worker"
    ):
        run_worker(sys.argv[2])
    else:
        run_parent()
