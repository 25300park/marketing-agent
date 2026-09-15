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


def make_ready_asset(db_path):
    from memory_store import MemoryStore
    from phase2i_test import (
        prepare_approved_content,
        prepare_ready_asset,
    )

    store = MemoryStore(str(db_path))
    content_id, _, _ = (
        prepare_approved_content(store)
    )
    asset = prepare_ready_asset(
        store,
        content_id,
    )
    return store, asset


def set_asset_columns(
    store,
    asset_id,
    **values,
):
    if not values:
        return
    columns = []
    params = []
    for key, value in values.items():
        columns.append(f"{key} = ?")
        params.append(value)
    params.append(asset_id)
    with store._connect() as conn:
        conn.execute(
            f"""
            UPDATE marketing_assets
            SET {", ".join(columns)}
            WHERE asset_id = ?
            """,
            tuple(params),
        )
        conn.commit()


def run_worker(db_path):
    from src.foundations.asset_hosting_contracts import (
        EXECUTION_MODE_NO_NETWORK,
        derive_hosting_key,
        validate_hosting_request,
        validate_hosted_asset,
    )
    from asset_hosting_provider import (
        AssetHostingProvider,
    )
    from asset_hosting_policy_registry import (
        AssetHostingPolicyRegistry,
    )
    from mock_asset_hosting_provider import (
        MockAssetHostingProvider,
    )
    from asset_hosting_gateway import (
        AssetHostingGateway,
    )

    base = Path(db_path)

    store, asset = make_ready_asset(
        str(base) + ".base"
    )
    gateway = AssetHostingGateway(store)

    request = gateway.build_request(
        asset["asset_id"]
    )
    canonical = validate_hosting_request(
        request
    )
    key1 = derive_hosting_key(asset)
    key2 = derive_hosting_key(
        store.get_marketing_asset(
            asset["asset_id"]
        )
    )

    require(
        key1 == key2
        and key1 == canonical["hosting_key"]
        and len(key1) == 64,
        "PHASE3C_DETERMINISTIC_HOSTING_KEY_PASS",
    )

    require(
        canonical["execution_mode"]
            == EXECUTION_MODE_NO_NETWORK
        and canonical["asset_id"]
            == asset["asset_id"]
        and canonical["content_id"]
            == asset["content_id"]
        and canonical["source_content_version"]
            == asset["source_content_version"]
        and canonical["asset_version"]
            == asset["version"]
        and canonical["checksum"]
            == asset["checksum"]
        and canonical["mime_type"]
            == "image/png",
        "PHASE3C_CANONICAL_REQUEST_PASS",
    )

    outcome = gateway.host_asset(
        asset["asset_id"]
    )
    hosted = validate_hosted_asset(
        outcome["hosted_asset"],
        outcome["policy"],
    )

    require(
        hosted["public_url"].startswith(
            "https://mock-assets.invalid/"
        )
        and hosted["hosting_key"]
            in hosted["public_url"]
        and hosted["network_used"] is False
        and hosted["execution_mode"]
            == EXECUTION_MODE_NO_NETWORK,
        "PHASE3C_MOCK_PUBLIC_URL_PASS",
    )

    require(
        hosted["checksum"]
            == asset["checksum"]
        and hosted["asset_id"]
            == asset["asset_id"]
        and hosted["content_id"]
            == asset["content_id"]
        and hosted["source_content_version"]
            == asset["source_content_version"]
        and hosted["asset_version"]
            == asset["version"],
        "PHASE3C_PROVENANCE_BINDING_PASS",
    )

    policy = outcome["policy"]
    require(
        policy["public_url_scheme"]
            == "https"
        and policy["allowed_public_host"]
            == "mock-assets.invalid"
        and set(policy["allowed_mime_types"])
            == {
                "image/jpeg",
                "image/png",
                "image/webp",
            },
        "PHASE3C_HOSTING_POLICY_PASS",
    )

    # Same source must deterministically map to the same descriptor.
    repeat = gateway.host_asset(
        asset["asset_id"]
    )
    require(
        repeat["hosted_asset"]["public_url"]
            == hosted["public_url"]
        and repeat["hosted_asset"][
            "provider_reference"
        ] == hosted["provider_reference"],
        "PHASE3C_IDEMPOTENT_MOCK_HOSTING_PASS",
    )

    # Not-ready asset must fail closed.
    store_nr, asset_nr = make_ready_asset(
        str(base) + ".notready"
    )
    set_asset_columns(
        store_nr,
        asset_nr["asset_id"],
        status="ARCHIVED",
    )
    require(
        expect_error(
            lambda: AssetHostingGateway(
                store_nr
            ).host_asset(
                asset_nr["asset_id"]
            ),
            "ASSET_HOSTING_REQUIRES_READY",
        ),
        "PHASE3C_NOT_READY_FAIL_CLOSED_PASS",
    )

    # Missing checksum must fail closed.
    store_ck, asset_ck = make_ready_asset(
        str(base) + ".checksum"
    )
    set_asset_columns(
        store_ck,
        asset_ck["asset_id"],
        checksum="",
    )
    require(
        expect_error(
            lambda: AssetHostingGateway(
                store_ck
            ).host_asset(
                asset_ck["asset_id"]
            ),
            "ASSET_HOSTING_CHECKSUM_REQUIRED",
        ),
        "PHASE3C_CHECKSUM_FAIL_CLOSED_PASS",
    )

    # Unsupported MIME must fail closed.
    store_mime, asset_mime = make_ready_asset(
        str(base) + ".mime"
    )
    set_asset_columns(
        store_mime,
        asset_mime["asset_id"],
        mime_type="image/gif",
    )
    require(
        expect_error(
            lambda: AssetHostingGateway(
                store_mime
            ).host_asset(
                asset_mime["asset_id"]
            ),
            "ASSET_HOSTING_MIME_UNSUPPORTED",
        ),
        "PHASE3C_MIME_FAIL_CLOSED_PASS",
    )

    # Invalid persisted provenance must fail closed.
    store_ver, asset_ver = make_ready_asset(
        str(base) + ".version"
    )
    set_asset_columns(
        store_ver,
        asset_ver["asset_id"],
        source_content_version=0,
    )
    require(
        expect_error(
            lambda: AssetHostingGateway(
                store_ver
            ).host_asset(
                asset_ver["asset_id"]
            ),
            "ASSET_HOSTING_PROVENANCE_INVALID",
        ),
        "PHASE3C_VERSION_FAIL_CLOSED_PASS",
    )

    # Registry rejects a provider that declares network execution.
    class NetworkProvider(AssetHostingProvider):
        provider_id = "NETWORK_PROVIDER"
        execution_mode = "NETWORK"

        def capabilities(self):
            return {
                "provider_id":
                    self.provider_id,
                "execution_mode":
                    self.execution_mode,
            }

        def host(self, request):
            return {}

    require(
        expect_error(
            lambda: AssetHostingPolicyRegistry()
            .register_provider(
                NetworkProvider()
            ),
            "ASSET_HOSTING_NETWORK_MODE_FORBIDDEN",
        ),
        "PHASE3C_NETWORK_PROVIDER_BLOCK_PASS",
    )

    # Provider result claiming network activity is rejected.
    class LyingProvider(AssetHostingProvider):
        provider_id = "LYING_PROVIDER"
        execution_mode = (
            EXECUTION_MODE_NO_NETWORK
        )

        def capabilities(self):
            return {
                "provider_id":
                    self.provider_id,
                "execution_mode":
                    self.execution_mode,
            }

        def host(self, request):
            result = (
                MockAssetHostingProvider()
                .host(request)
            )
            result["provider_id"] = (
                self.provider_id
            )
            result["network_used"] = True
            return result

    registry_lying = (
        AssetHostingPolicyRegistry()
    )
    registry_lying.register_provider(
        LyingProvider()
    )
    gateway_lying = AssetHostingGateway(
        store,
        policy_registry=registry_lying,
    )
    require(
        expect_error(
            lambda: gateway_lying.host_asset(
                asset["asset_id"],
                provider_id="LYING_PROVIDER",
            ),
            "ASSET_HOSTING_NETWORK_MODE_FORBIDDEN",
        ),
        "PHASE3C_NETWORK_RESULT_BLOCK_PASS",
    )

    # Invalid public URL is rejected without probing it.
    class BadUrlProvider(AssetHostingProvider):
        provider_id = "BAD_URL_PROVIDER"
        execution_mode = (
            EXECUTION_MODE_NO_NETWORK
        )

        def capabilities(self):
            return {
                "provider_id":
                    self.provider_id,
                "execution_mode":
                    self.execution_mode,
            }

        def host(self, request):
            result = (
                MockAssetHostingProvider()
                .host(request)
            )
            result["provider_id"] = (
                self.provider_id
            )
            result["public_url"] = (
                "http://localhost/"
                + request["hosting_key"]
                + "/asset.png"
            )
            return result

    registry_url = AssetHostingPolicyRegistry()
    registry_url.register_provider(
        BadUrlProvider()
    )
    gateway_url = AssetHostingGateway(
        store,
        policy_registry=registry_url,
    )
    require(
        expect_error(
            lambda: gateway_url.host_asset(
                asset["asset_id"],
                provider_id=
                    "BAD_URL_PROVIDER",
            ),
            "ASSET_HOSTING_PUBLIC_URL_INVALID",
        ),
        "PHASE3C_INVALID_PUBLIC_URL_FAIL_CLOSED_PASS",
    )

    # Provider provenance mismatch is rejected.
    class MismatchProvider(
        AssetHostingProvider
    ):
        provider_id = "MISMATCH_PROVIDER"
        execution_mode = (
            EXECUTION_MODE_NO_NETWORK
        )

        def capabilities(self):
            return {
                "provider_id":
                    self.provider_id,
                "execution_mode":
                    self.execution_mode,
            }

        def host(self, request):
            result = (
                MockAssetHostingProvider()
                .host(request)
            )
            result["provider_id"] = (
                self.provider_id
            )
            result["checksum"] = (
                "sha256:mismatch"
            )
            return result

    registry_mismatch = (
        AssetHostingPolicyRegistry()
    )
    registry_mismatch.register_provider(
        MismatchProvider()
    )
    gateway_mismatch = AssetHostingGateway(
        store,
        policy_registry=
            registry_mismatch,
    )
    require(
        expect_error(
            lambda: gateway_mismatch.host_asset(
                asset["asset_id"],
                provider_id=
                    "MISMATCH_PROVIDER",
            ),
            "ASSET_HOSTING_PROVENANCE_MISMATCH",
        ),
        "PHASE3C_PROVIDER_MISMATCH_FAIL_CLOSED_PASS",
    )

    # Default provider capability remains explicitly mock/no-network.
    caps = (
        gateway.policy_registry
        .resolve_provider(
            "MOCK_ASSET_HOST"
        )
        .capabilities()
    )
    require(
        caps["execution_mode"]
            == EXECUTION_MODE_NO_NETWORK
        and caps["network_allowed"]
            is False
        and caps["mock_only"]
            is True,
        "PHASE3C_NO_NETWORK_ENFORCEMENT_PASS",
    )

    print("PHASE3C_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = (
            Path(temp_dir)
            / "phase3c_test.db"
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
            "PHASE3C_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE3C_ASSET_HOSTING_GATEWAY_PASS = True"
    )


if __name__ == "__main__":
    if (
        len(sys.argv) >= 3
        and sys.argv[1] == "--worker"
    ):
        run_worker(sys.argv[2])
    else:
        run_parent()
