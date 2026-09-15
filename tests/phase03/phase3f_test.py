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
    from phase2i_test import (
        prepare_approved_content,
        prepare_ready_asset,
    )
    from publisher_job_service import PublisherJobService
    from publishing_execution_service import PublishingExecutionService
    from publisher_adapter_registry import PublisherAdapterRegistry
    from src.foundations.publishing_contracts import (
        validate_publish_request,
        sha256_json,
    )
    from src.foundations.instagram_adapter_contracts import (
        validate_instagram_preview,
        validate_instagram_request,
    )
    from instagram_mock_publisher_adapter import (
        InstagramMockPublisherAdapter,
    )

    store = MemoryStore(db_path)
    content_id, approval, _ = (
        prepare_approved_content(store)
    )
    asset = prepare_ready_asset(
        store,
        content_id,
    )

    publisher = PublisherJobService(store)
    job = publisher.create_job(
        approval["approval_id"],
        {
            "job_id": "PUB_PHASE3F_001",
            "channel": "INSTAGRAM",
            "target_ref": "MRHOMES_IG",
            "asset_ids": [
                asset["asset_id"],
            ],
        },
    )
    publisher.mark_preview_ready(job["job_id"])

    service = PublishingExecutionService(store)
    request = service.build_request(job["job_id"])

    preview = validate_instagram_preview(
        request["preview_payload"]
    )
    require(
        preview["adapter"] == "META_INSTAGRAM"
        and preview["method"] == "POST"
        and preview["resource"]
            == "/{ig-user-id}/media"
        and preview["body"]["caption"]
        and preview["body"]["published"] is False
        and preview["execute"] is False
        and preview["asset_ids"]
            == [asset["asset_id"]]
        and preview["body"]["asset_ids"]
            == [asset["asset_id"]],
        "PHASE3F_INSTAGRAM_PREVIEW_CONTRACT_PASS",
    )

    normalized = validate_instagram_request(
        request
    )
    require(
        normalized["channel"] == "INSTAGRAM"
        and normalized["preview_payload"][
            "target_ref"
        ] == "MRHOMES_IG",
        "PHASE3F_INSTAGRAM_REQUEST_CONTRACT_PASS",
    )

    adapter = service.registry.resolve(
        "INSTAGRAM"
    )
    require(
        isinstance(
            adapter,
            InstagramMockPublisherAdapter,
        )
        and adapter.adapter_id
            == "MOCK_INSTAGRAM",
        "PHASE3F_DEDICATED_ADAPTER_REGISTRATION_PASS",
    )

    outcome = service.execute(
        job["job_id"]
    )
    result = outcome["result"]
    require(
        result["status"] == "SUCCESS"
        and result["channel"] == "INSTAGRAM"
        and result["network_used"] is False
        and result["provider_reference"]
            == (
                "mock-instagram://"
                + outcome["request"][
                    "idempotency_key"
                ]
            )
        and result["message"]
            == "MOCK_INSTAGRAM_MEDIA_VALIDATED",
        "PHASE3F_MOCK_INSTAGRAM_EXECUTION_PASS",
    )

    secure = service.execute(
        job["job_id"],
        credential_ref=(
            "credential-ref://instagram/"
            "primary-publisher"
        ),
        credential_metadata={
            "channel": "INSTAGRAM",
            "credential_type":
                "IG_USER_TOKEN_REF",
            "scopes": [
                "instagram_content_publish",
            ],
            "expires_at":
                "2099-12-31T23:59:59+00:00",
            "rotation_status": "ACTIVE",
            "label": "Instagram Publisher",
        },
    )
    require(
        secure["result"]["status"] == "SUCCESS"
        and secure["request"][
            "credential_ref"
        ] == "credential-ref://instagram/***"
        and "primary-publisher"
            not in str(secure),
        "PHASE3F_CREDENTIAL_SECURITY_INTEGRATION_PASS",
    )

    base = copy.deepcopy(request)

    def invalid_request(
        mutate,
        expected,
    ):
        candidate = copy.deepcopy(base)
        mutate(candidate)
        candidate["preview_payload_hash"] = (
            sha256_json(
                candidate[
                    "preview_payload"
                ]
            )
        )
        candidate = validate_publish_request(
            candidate
        )
        return expect_error(
            lambda:
                validate_instagram_request(
                    candidate
                ),
            expected,
        )

    require(
        invalid_request(
            lambda x:
                x["preview_payload"]
                .__setitem__(
                    "method",
                    "PUT",
                ),
            "INSTAGRAM_METHOD_INVALID",
        ),
        "PHASE3F_METHOD_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x:
                x["preview_payload"]
                .__setitem__(
                    "resource",
                    "/{ig-user-id}/media_publish",
                ),
            "INSTAGRAM_RESOURCE_INVALID",
        ),
        "PHASE3F_RESOURCE_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x:
                x["preview_payload"]["body"]
                .__setitem__(
                    "caption",
                    "   ",
                ),
            "INSTAGRAM_CAPTION_REQUIRED",
        ),
        "PHASE3F_CAPTION_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x:
                x["preview_payload"]
                .__setitem__(
                    "asset_ids",
                    [],
                ),
            "INSTAGRAM_ASSET_IDS_REQUIRED",
        ),
        "PHASE3F_TOP_LEVEL_ASSET_REQUIRED_PASS",
    )

    require(
        invalid_request(
            lambda x:
                x["preview_payload"]["body"]
                .__setitem__(
                    "asset_ids",
                    [],
                ),
            "INSTAGRAM_BODY_ASSET_IDS_REQUIRED",
        ),
        "PHASE3F_BODY_ASSET_REQUIRED_PASS",
    )

    require(
        invalid_request(
            lambda x:
                x["preview_payload"]["body"]
                .__setitem__(
                    "asset_ids",
                    [
                        "ASSET_DIFFERENT",
                    ],
                ),
            "INSTAGRAM_ASSET_IDS_MISMATCH",
        ),
        "PHASE3F_ASSET_LIST_MISMATCH_PASS",
    )

    require(
        invalid_request(
            lambda x:
                x["preview_payload"]
                .__setitem__(
                    "asset_ids",
                    [
                        asset["asset_id"],
                        asset["asset_id"],
                    ],
                ),
            "INSTAGRAM_ASSET_IDS_DUPLICATE",
        ),
        "PHASE3F_DUPLICATE_ASSET_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x:
                x["preview_payload"]["body"]
                .__setitem__(
                    "published",
                    True,
                ),
            "INSTAGRAM_PUBLISHED_MUST_BE_FALSE",
        ),
        "PHASE3F_PUBLISHED_FALSE_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x:
                x["preview_payload"]
                .__setitem__(
                    "execute",
                    True,
                ),
            "INSTAGRAM_EXECUTE_MUST_BE_FALSE",
        ),
        "PHASE3F_EXECUTE_FALSE_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x:
                x["preview_payload"]
                .__setitem__(
                    "adapter",
                    "INSTAGRAM",
                ),
            "INSTAGRAM_ADAPTER_INVALID",
        ),
        "PHASE3F_ADAPTER_FAIL_CLOSED_PASS",
    )

    wrong_channel = copy.deepcopy(
        base
    )
    wrong_channel["channel"] = "FACEBOOK"
    wrong_channel = validate_publish_request(
        wrong_channel
    )
    require(
        expect_error(
            lambda:
                validate_instagram_request(
                    wrong_channel
                ),
            "INSTAGRAM_CHANNEL_REQUIRED",
        ),
        "PHASE3F_CHANNEL_FAIL_CLOSED_PASS",
    )

    registry = PublisherAdapterRegistry()
    registry.register(
        InstagramMockPublisherAdapter()
    )
    caps = registry.resolve(
        "INSTAGRAM"
    ).capabilities()
    require(
        caps["execution_mode"]
            == "NO_NETWORK"
        and caps["network_allowed"]
            is False
        and caps["mock_only"]
            is True
        and caps["media_required"]
            is True
        and caps["requires_asset_ids"]
            is True,
        "PHASE3F_NO_NETWORK_ENFORCEMENT_PASS",
    )

    print("PHASE3F_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = (
            Path(temp_dir)
            / "phase3f_test.db"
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
            print(
                result.stdout,
                end="",
            )
        if result.stderr:
            print(
                result.stderr,
                end="",
                file=sys.stderr,
            )
        require(
            result.returncode == 0,
            "PHASE3F_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE3F_INSTAGRAM_MOCK_ADAPTER_PASS = True"
    )


if __name__ == "__main__":
    if (
        len(sys.argv) >= 3
        and sys.argv[1] == "--worker"
    ):
        run_worker(sys.argv[2])
    else:
        run_parent()
