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
    from src.foundations.publishing_contracts import (
        validate_publish_request,
        sha256_json,
    )
    from src.foundations.telegram_adapter_contracts import (
        validate_telegram_preview,
        validate_telegram_request,
    )
    from telegram_mock_publisher_adapter import (
        TelegramMockPublisherAdapter,
    )

    store = MemoryStore(db_path)
    _, approval, _ = prepare_approved_content(store)

    publisher = PublisherJobService(store)
    job = publisher.create_job(
        approval["approval_id"],
        {
            "job_id": "PUB_PHASE3G_001",
            "channel": "TELEGRAM",
            "target_ref": "MRHOMES_TELEGRAM",
        },
    )
    publisher.mark_preview_ready(job["job_id"])

    service = PublishingExecutionService(store)
    request = service.build_request(job["job_id"])

    preview = validate_telegram_preview(
        request["preview_payload"]
    )
    require(
        preview["adapter"] == "TELEGRAM"
        and preview["method"] == "POST"
        and preview["resource"] == "/sendMessage"
        and bool(preview["body"]["text"])
        and preview["body"]["disable_notification"] is True
        and preview["asset_ids"] == []
        and preview["execute"] is False,
        "PHASE3G_TELEGRAM_PREVIEW_CONTRACT_PASS",
    )

    normalized = validate_telegram_request(
        request
    )
    require(
        normalized["channel"] == "TELEGRAM"
        and normalized["preview_payload"]["target_ref"]
            == "MRHOMES_TELEGRAM",
        "PHASE3G_TELEGRAM_REQUEST_CONTRACT_PASS",
    )

    adapter = service.registry.resolve("TELEGRAM")
    require(
        isinstance(
            adapter,
            TelegramMockPublisherAdapter,
        )
        and adapter.adapter_id == "MOCK_TELEGRAM",
        "PHASE3G_DEDICATED_ADAPTER_REGISTRATION_PASS",
    )

    outcome = service.execute(job["job_id"])
    result = outcome["result"]
    require(
        result["status"] == "SUCCESS"
        and result["channel"] == "TELEGRAM"
        and result["network_used"] is False
        and result["provider_reference"]
            == (
                "mock-telegram://"
                + outcome["request"]["idempotency_key"]
            )
        and result["message"]
            == "MOCK_TELEGRAM_SENDMESSAGE_VALIDATED",
        "PHASE3G_MOCK_TELEGRAM_EXECUTION_PASS",
    )

    secure = service.execute(
        job["job_id"],
        credential_ref=(
            "credential-ref://telegram/"
            "primary-bot"
        ),
        credential_metadata={
            "channel": "TELEGRAM",
            "credential_type": "BOT_TOKEN_REF",
            "scopes": ["messages:send"],
            "expires_at":
                "2099-12-31T23:59:59+00:00",
            "rotation_status": "ACTIVE",
            "label": "Telegram Publisher",
        },
    )
    require(
        secure["result"]["status"] == "SUCCESS"
        and secure["request"]["credential_ref"]
            == "credential-ref://telegram/***"
        and "primary-bot" not in str(secure),
        "PHASE3G_CREDENTIAL_SECURITY_INTEGRATION_PASS",
    )

    base = copy.deepcopy(request)

    def invalid_request(mutate, expected):
        candidate = copy.deepcopy(base)
        mutate(candidate)
        candidate["preview_payload_hash"] = (
            sha256_json(
                candidate["preview_payload"]
            )
        )
        candidate = validate_publish_request(
            candidate
        )
        return expect_error(
            lambda: validate_telegram_request(
                candidate
            ),
            expected,
        )

    require(
        invalid_request(
            lambda x: x["preview_payload"].__setitem__(
                "method", "PUT"
            ),
            "TELEGRAM_METHOD_INVALID",
        ),
        "PHASE3G_METHOD_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x: x["preview_payload"].__setitem__(
                "resource", "/sendPhoto"
            ),
            "TELEGRAM_RESOURCE_INVALID",
        ),
        "PHASE3G_RESOURCE_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x: x["preview_payload"]["body"].__setitem__(
                "text", "   "
            ),
            "TELEGRAM_TEXT_REQUIRED",
        ),
        "PHASE3G_TEXT_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x: x["preview_payload"]["body"].__setitem__(
                "disable_notification", False
            ),
            "TELEGRAM_DISABLE_NOTIFICATION_TRUE_REQUIRED",
        ),
        "PHASE3G_DISABLE_NOTIFICATION_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x: x["preview_payload"].__setitem__(
                "execute", True
            ),
            "TELEGRAM_EXECUTE_MUST_BE_FALSE",
        ),
        "PHASE3G_EXECUTE_FALSE_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x: x["preview_payload"].__setitem__(
                "adapter", "GENERIC"
            ),
            "TELEGRAM_ADAPTER_INVALID",
        ),
        "PHASE3G_ADAPTER_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x: x["preview_payload"].__setitem__(
                "asset_ids", ["ASSET_1", "ASSET_1"]
            ),
            "TELEGRAM_ASSET_IDS_DUPLICATE",
        ),
        "PHASE3G_DUPLICATE_ASSET_FAIL_CLOSED_PASS",
    )

    require(
        invalid_request(
            lambda x: x["preview_payload"].__setitem__(
                "asset_ids", ["   "]
            ),
            "TELEGRAM_ASSET_IDS_INVALID",
        ),
        "PHASE3G_BLANK_ASSET_FAIL_CLOSED_PASS",
    )

    wrong_channel = copy.deepcopy(base)
    wrong_channel["channel"] = "GENERIC"
    wrong_channel = validate_publish_request(
        wrong_channel
    )
    require(
        expect_error(
            lambda: validate_telegram_request(
                wrong_channel
            ),
            "TELEGRAM_CHANNEL_REQUIRED",
        ),
        "PHASE3G_CHANNEL_FAIL_CLOSED_PASS",
    )

    registry = PublisherAdapterRegistry()
    registry.register(
        TelegramMockPublisherAdapter()
    )
    caps = registry.resolve(
        "TELEGRAM"
    ).capabilities()
    require(
        caps["execution_mode"] == "NO_NETWORK"
        and caps["network_allowed"] is False
        and caps["mock_only"] is True
        and caps["resource"] == "/sendMessage",
        "PHASE3G_NO_NETWORK_ENFORCEMENT_PASS",
    )

    print("PHASE3G_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase3g_test.db"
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
            "PHASE3G_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE3G_TELEGRAM_MOCK_ADAPTER_PASS = True"
    )


if __name__ == "__main__":
    if (
        len(sys.argv) >= 3
        and sys.argv[1] == "--worker"
    ):
        run_worker(sys.argv[2])
    else:
        run_parent()
