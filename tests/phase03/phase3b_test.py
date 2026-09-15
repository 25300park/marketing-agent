# -*- coding: utf-8 -*-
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

    from src.foundations.credential_contracts import (
        parse_credential_ref,
        redact_credential_ref,
        assert_no_raw_secret,
    )
    from credential_policy_registry import (
        CredentialPolicyRegistry,
    )
    from credential_security_service import (
        CredentialSecurityService,
    )
    from publishing_execution_service import (
        PublishingExecutionService,
    )

    parsed = parse_credential_ref(
        "credential-ref://facebook/page-publisher-primary"
    )
    require(
        parsed["scheme"] == "credential-ref"
        and parsed["channel"] == "FACEBOOK"
        and parsed["name"] == "page-publisher-primary",
        "PHASE3B_CREDENTIAL_REFERENCE_PASS",
    )

    require(
        redact_credential_ref(
            "credential-ref://facebook/page-publisher-primary"
        )
        == "credential-ref://facebook/***",
        "PHASE3B_REFERENCE_REDACTION_PASS",
    )

    registry = CredentialPolicyRegistry()
    policy = registry.get_policy("FACEBOOK")
    require(
        policy["channel"] == "FACEBOOK"
        and "PAGE_ACCESS_TOKEN_REF"
            in policy["credential_types"]
        and "pages_manage_posts"
            in policy["required_scopes"],
        "PHASE3B_CHANNEL_POLICY_PASS",
    )

    security = CredentialSecurityService(
        registry=registry
    )
    valid = security.validate(
        channel="FACEBOOK",
        credential_ref=(
            "credential-ref://facebook/"
            "page-publisher-primary"
        ),
        credential_metadata={
            "channel": "FACEBOOK",
            "credential_type":
                "PAGE_ACCESS_TOKEN_REF",
            "scopes": [
                "pages_manage_posts",
            ],
            "expires_at":
                "2099-12-31T23:59:59+00:00",
            "rotation_status": "ACTIVE",
            "label": "Primary Page Publisher",
        },
    )
    require(
        valid["valid"] is True
        and valid["credential_ref_redacted"]
            == "credential-ref://facebook/***"
        and valid["credential_type"]
            == "PAGE_ACCESS_TOKEN_REF"
        and valid["scopes"]
            == ["pages_manage_posts"]
        and "page-publisher-primary"
            not in str(valid),
        "PHASE3B_SECURITY_CONTEXT_PASS",
    )

    require(
        expect_error(
            lambda: security.validate(
                channel="INSTAGRAM",
                credential_ref=(
                    "credential-ref://facebook/"
                    "page-publisher-primary"
                ),
                credential_metadata={
                    "channel": "INSTAGRAM",
                    "credential_type":
                        "IG_USER_TOKEN_REF",
                    "scopes": [
                        "instagram_content_publish"
                    ],
                    "expires_at":
                        "2099-12-31T23:59:59+00:00",
                    "rotation_status": "ACTIVE",
                },
            ),
            "CREDENTIAL_CHANNEL_MISMATCH",
        ),
        "PHASE3B_CROSS_CHANNEL_BLOCK_PASS",
    )

    require(
        expect_error(
            lambda: security.validate(
                channel="FACEBOOK",
                credential_ref=(
                    "credential-ref://facebook/x"
                ),
                credential_metadata={
                    "channel": "FACEBOOK",
                    "credential_type":
                        "BOT_TOKEN_REF",
                    "scopes": [
                        "pages_manage_posts"
                    ],
                    "expires_at":
                        "2099-12-31T23:59:59+00:00",
                    "rotation_status": "ACTIVE",
                },
            ),
            "CREDENTIAL_TYPE_INVALID",
        ),
        "PHASE3B_TYPE_POLICY_BLOCK_PASS",
    )

    require(
        expect_error(
            lambda: security.validate(
                channel="FACEBOOK",
                credential_ref=(
                    "credential-ref://facebook/x"
                ),
                credential_metadata={
                    "channel": "FACEBOOK",
                    "credential_type":
                        "PAGE_ACCESS_TOKEN_REF",
                    "scopes": [],
                    "expires_at":
                        "2099-12-31T23:59:59+00:00",
                    "rotation_status": "ACTIVE",
                },
            ),
            "CREDENTIAL_REQUIRED_SCOPE_MISSING",
        ),
        "PHASE3B_REQUIRED_SCOPE_BLOCK_PASS",
    )

    require(
        expect_error(
            lambda: security.validate(
                channel="FACEBOOK",
                credential_ref=(
                    "credential-ref://facebook/x"
                ),
                credential_metadata={
                    "channel": "FACEBOOK",
                    "credential_type":
                        "PAGE_ACCESS_TOKEN_REF",
                    "scopes": [
                        "pages_manage_posts",
                        "admin:all",
                    ],
                    "expires_at":
                        "2099-12-31T23:59:59+00:00",
                    "rotation_status": "ACTIVE",
                },
            ),
            "CREDENTIAL_SCOPE_INVALID",
        ),
        "PHASE3B_SCOPE_POLICY_BLOCK_PASS",
    )

    require(
        expect_error(
            lambda: security.validate(
                channel="FACEBOOK",
                credential_ref=(
                    "credential-ref://facebook/x"
                ),
                credential_metadata={
                    "channel": "FACEBOOK",
                    "credential_type":
                        "PAGE_ACCESS_TOKEN_REF",
                    "scopes": [
                        "pages_manage_posts"
                    ],
                    "expires_at":
                        "2020-01-01T00:00:00+00:00",
                    "rotation_status": "ACTIVE",
                },
            ),
            "CREDENTIAL_EXPIRED",
        ),
        "PHASE3B_EXPIRY_BLOCK_PASS",
    )

    require(
        expect_error(
            lambda: security.validate(
                channel="FACEBOOK",
                credential_ref=(
                    "credential-ref://facebook/x"
                ),
                credential_metadata={
                    "channel": "FACEBOOK",
                    "credential_type":
                        "PAGE_ACCESS_TOKEN_REF",
                    "scopes": [
                        "pages_manage_posts"
                    ],
                    "expires_at":
                        "2099-12-31T23:59:59+00:00",
                    "rotation_status": "REVOKED",
                },
            ),
            "CREDENTIAL_ROTATION_STATUS_INVALID",
        ),
        "PHASE3B_ROTATION_BLOCK_PASS",
    )

    require(
        expect_error(
            lambda: assert_no_raw_secret({
                "token": "abc123"
            }),
            "RAW_SECRET_FIELD_FORBIDDEN",
        )
        and expect_error(
            lambda: assert_no_raw_secret({
                "note":
                    "-----BEGIN PRIVATE KEY-----"
            }),
            "RAW_SECRET_VALUE_FORBIDDEN",
        )
        and expect_error(
            lambda: assert_no_raw_secret({
                "note":
                    "Bearer abcdefghijklmnopqrstuvwxyz123456"
            }),
            "RAW_SECRET_VALUE_FORBIDDEN",
        ),
        "PHASE3B_RAW_SECRET_INJECTION_BLOCK_PASS",
    )

    # Real Phase 3-A bridge regression with policy validation.
    store = MemoryStore(db_path)
    content_id, approval, _, = (
        prepare_approved_content(store)
    )
    publisher = PublisherJobService(store)
    job = publisher.create_job(
        approval["approval_id"],
        {
            "job_id": "PUB_PHASE3B_001",
            "channel": "FACEBOOK",
            "target_ref": "MRHOMES_FB",
        },
    )
    publisher.mark_preview_ready(
        job["job_id"]
    )

    execution = PublishingExecutionService(
        store
    )
    outcome = execution.execute(
        job["job_id"],
        metadata={
            "phase": "3-B",
        },
        credential_ref=(
            "credential-ref://facebook/"
            "page-publisher-primary"
        ),
        credential_metadata={
            "channel": "FACEBOOK",
            "credential_type":
                "PAGE_ACCESS_TOKEN_REF",
            "scopes": [
                "pages_manage_posts"
            ],
            "expires_at":
                "2099-12-31T23:59:59+00:00",
            "rotation_status": "ACTIVE",
            "label": "Primary Page Publisher",
        },
    )

    request = outcome["request"]
    require(
        outcome["result"]["status"] == "SUCCESS"
        and outcome["result"]["network_used"] is False
        and request["credential_ref"]
            == "credential-ref://facebook/***"
        and request["credential_context"][
            "credential_ref_redacted"
        ] == "credential-ref://facebook/***"
        and "page-publisher-primary"
            not in str(outcome),
        "PHASE3B_EXECUTION_SECURITY_GATE_PASS",
    )

    require(
        expect_error(
            lambda: execution.execute(
                job["job_id"],
                credential_ref=(
                    "credential-ref://facebook/x"
                ),
                credential_metadata={
                    "channel": "FACEBOOK",
                    "credential_type":
                        "PAGE_ACCESS_TOKEN_REF",
                    "scopes": [
                        "pages_manage_posts"
                    ],
                    "expires_at":
                        "2099-12-31T23:59:59+00:00",
                    "rotation_status": "ACTIVE",
                    "api_key": "SHOULD_NOT_PASS",
                },
            ),
            "RAW_SECRET_FIELD_FORBIDDEN",
        ),
        "PHASE3B_EXECUTION_SECRET_FAIL_CLOSED_PASS",
    )

    # Phase 3-A compatibility: credential-free mock execution remains valid.
    legacy = execution.execute(
        job["job_id"],
        metadata={"phase": "3-A-regression"},
    )
    require(
        legacy["result"]["status"] == "SUCCESS"
        and legacy["request"]["credential_ref"] == ""
        and legacy["request"]["credential_context"] == {},
        "PHASE3B_PHASE3A_REGRESSION_PASS",
    )

    print("PHASE3B_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase3b_test.db"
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
            "PHASE3B_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE3B_CREDENTIAL_SECURITY_POLICY_PASS = True"
    )


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--worker":
        run_worker(sys.argv[2])
    else:
        run_parent()
