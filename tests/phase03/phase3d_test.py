# -*- coding: utf-8 -*-
import copy
import subprocess
import sys
import tempfile
from pathlib import Path


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= True")


def expect_error(fn, expected):
    try:
        fn()
    except ValueError as exc:
        return str(exc) == expected
    return False


def run_worker(db_path):
    from memory_store import MemoryStore
    from phase2i_test import prepare_approved_content
    from publisher_job_service import PublisherJobService
    from publishing_execution_service import PublishingExecutionService
    from publisher_adapter_registry import PublisherAdapterRegistry
    from src.foundations.publishing_contracts import validate_publish_request
    from src.foundations.wordpress_adapter_contracts import (
        validate_wordpress_preview,
        validate_wordpress_request,
    )
    from wordpress_mock_publisher_adapter import (
        WordPressMockPublisherAdapter,
    )

    store = MemoryStore(db_path)
    _, approval, _ = prepare_approved_content(store)
    publisher = PublisherJobService(store)

    job = publisher.create_job(
        approval["approval_id"],
        {
            "job_id": "PUB_PHASE3D_001",
            "channel": "WORDPRESS",
            "target_ref": "MRHOMES_WP",
        },
    )
    publisher.mark_preview_ready(job["job_id"])

    service = PublishingExecutionService(store)
    request = service.build_request(job["job_id"])

    preview = validate_wordpress_preview(
        request["preview_payload"]
    )
    require(
        preview["adapter"] == "WORDPRESS"
        and preview["method"] == "POST"
        and preview["resource"] == "/wp/v2/posts"
        and preview["body"]["status"] == "draft"
        and preview["execute"] is False,
        "PHASE3D_WORDPRESS_PREVIEW_CONTRACT_PASS",
    )

    normalized = validate_wordpress_request(request)
    require(
        normalized["channel"] == "WORDPRESS"
        and normalized["preview_payload"]["target_ref"]
            == "MRHOMES_WP",
        "PHASE3D_WORDPRESS_REQUEST_CONTRACT_PASS",
    )

    adapter = service.registry.resolve("WORDPRESS")
    require(
        isinstance(
            adapter,
            WordPressMockPublisherAdapter,
        )
        and adapter.adapter_id == "MOCK_WORDPRESS",
        "PHASE3D_DEDICATED_ADAPTER_REGISTRATION_PASS",
    )

    outcome = service.execute(job["job_id"])
    result = outcome["result"]
    require(
        result["status"] == "SUCCESS"
        and result["channel"] == "WORDPRESS"
        and result["network_used"] is False
        and result["provider_reference"]
            == (
                "mock-wordpress://"
                + outcome["request"]["idempotency_key"]
            )
        and result["message"]
            == "MOCK_WORDPRESS_DRAFT_VALIDATED",
        "PHASE3D_MOCK_WORDPRESS_EXECUTION_PASS",
    )

    # Credential security integration uses only a reference + metadata.
    secure = service.execute(
        job["job_id"],
        credential_ref=(
            "credential-ref://wordpress/"
            "primary-publisher"
        ),
        credential_metadata={
            "channel": "WORDPRESS",
            "credential_type":
                "APP_PASSWORD_REF",
            "scopes": [
                "posts:write",
            ],
            "expires_at":
                "2099-12-31T23:59:59+00:00",
            "rotation_status": "ACTIVE",
            "label": "WordPress Publisher",
        },
    )
    require(
        secure["result"]["status"] == "SUCCESS"
        and secure["request"]["credential_ref"]
            == "credential-ref://wordpress/***"
        and "primary-publisher"
            not in str(secure),
        "PHASE3D_CREDENTIAL_SECURITY_INTEGRATION_PASS",
    )

    base = copy.deepcopy(request)

    def invalid_request(
        mutate,
        expected,
    ):
        candidate = copy.deepcopy(base)
        mutate(candidate)
        # Re-hash if preview itself changed, so WordPress contract
        # is the gate being tested rather than Phase 3-A hash drift.
        from src.foundations.publishing_contracts import sha256_json
        candidate["preview_payload_hash"] = (
            sha256_json(
                candidate["preview_payload"]
            )
        )
        candidate = validate_publish_request(
            candidate
        )
        return expect_error(
            lambda: validate_wordpress_request(
                candidate
            ),
            expected,
        )

    require(
        invalid_request(
            lambda x: x["preview_payload"].__setitem__(
                "method",
                "PUT",
            ),
            "WORDPRESS_METHOD_INVALID",
        ),
        "PHASE3D_METHOD_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x: x["preview_payload"].__setitem__(
                "resource",
                "/wp/v2/pages",
            ),
            "WORDPRESS_RESOURCE_INVALID",
        ),
        "PHASE3D_RESOURCE_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x: x["preview_payload"]["body"].__setitem__(
                "status",
                "publish",
            ),
            "WORDPRESS_DRAFT_STATUS_REQUIRED",
        ),
        "PHASE3D_DRAFT_ONLY_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x: x["preview_payload"].__setitem__(
                "execute",
                True,
            ),
            "WORDPRESS_EXECUTE_MUST_BE_FALSE",
        ),
        "PHASE3D_EXECUTE_FALSE_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x: x["preview_payload"]["body"].__setitem__(
                "title",
                "   ",
            ),
            "WORDPRESS_TITLE_REQUIRED",
        ),
        "PHASE3D_TITLE_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x: x["preview_payload"]["body"].__setitem__(
                "content",
                "",
            ),
            "WORDPRESS_CONTENT_REQUIRED",
        ),
        "PHASE3D_CONTENT_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x: x["preview_payload"].__setitem__(
                "adapter",
                "GENERIC",
            ),
            "WORDPRESS_ADAPTER_INVALID",
        ),
        "PHASE3D_ADAPTER_FAIL_CLOSED_PASS",
    )

    wrong_channel = copy.deepcopy(base)
    wrong_channel["channel"] = "FACEBOOK"
    wrong_channel = validate_publish_request(
        wrong_channel
    )
    require(
        expect_error(
            lambda: validate_wordpress_request(
                wrong_channel
            ),
            "WORDPRESS_CHANNEL_REQUIRED",
        ),
        "PHASE3D_CHANNEL_FAIL_CLOSED_PASS",
    )

    # Explicit registry with the dedicated adapter is still NO_NETWORK.
    registry = PublisherAdapterRegistry()
    registry.register(
        WordPressMockPublisherAdapter()
    )
    caps = registry.resolve(
        "WORDPRESS"
    ).capabilities()
    require(
        caps["execution_mode"] == "NO_NETWORK"
        and caps["network_allowed"] is False
        and caps["mock_only"] is True,
        "PHASE3D_NO_NETWORK_ENFORCEMENT_PASS",
    )

    print("PHASE3D_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = (
            Path(temp_dir)
            / "phase3d_test.db"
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
            "PHASE3D_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE3D_WORDPRESS_MOCK_ADAPTER_PASS = True"
    )


if __name__ == "__main__":
    if (
        len(sys.argv) >= 3
        and sys.argv[1] == "--worker"
    ):
        run_worker(sys.argv[2])
    else:
        run_parent()
