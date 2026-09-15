from __future__ import annotations

import argparse
import os
from dataclasses import dataclass
from typing import Mapping

CANONICAL_ENV = {
    "meta_credential_ref": "MARKETING_META_CREDENTIAL_REF",
    "facebook_credential_ref": "MARKETING_FACEBOOK_CREDENTIAL_REF",
    "facebook_page_id": "MARKETING_FACEBOOK_PAGE_ID",
    "instagram_credential_ref": "MARKETING_INSTAGRAM_CREDENTIAL_REF",
    "instagram_account_id": "MARKETING_INSTAGRAM_ACCOUNT_ID",
}

SECRET_FIELDS = {
    "access_token",
    "app_secret",
    "page_access_token",
    "client_secret",
}

CHANNEL_FIELDS = {
    "FACEBOOK": (
        "facebook_credential_ref",
        "facebook_page_id",
    ),
    "INSTAGRAM": (
        "instagram_credential_ref",
        "instagram_account_id",
    ),
}

SHARED_FIELDS = (
    "meta_credential_ref",
)


@dataclass(frozen=True)
class FieldCheck:
    field: str
    env_name: str
    configured: bool


@dataclass(frozen=True)
class ChannelCheck:
    channel: str
    ready: bool
    fields: tuple[FieldCheck, ...]


def _present(value: str | None) -> bool:
    return bool((value or "").strip())


def check_field(field: str, environ: Mapping[str, str]) -> FieldCheck:
    env_name = CANONICAL_ENV[field]
    return FieldCheck(
        field=field,
        env_name=env_name,
        configured=_present(environ.get(env_name)),
    )


def check_channel(channel: str, environ: Mapping[str, str]) -> ChannelCheck:
    fields = tuple(check_field(field, environ) for field in CHANNEL_FIELDS[channel])
    return ChannelCheck(
        channel=channel,
        ready=all(item.configured for item in fields),
        fields=fields,
    )


def check_shared(environ: Mapping[str, str]) -> tuple[FieldCheck, ...]:
    return tuple(check_field(field, environ) for field in SHARED_FIELDS)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only Marketing Agent live credential precheck."
    )
    parser.add_argument(
        "--channel",
        choices=("facebook", "instagram", "all"),
        default="all",
        help="Limit readiness output to one channel.",
    )
    args = parser.parse_args()

    print("=== LIVE CREDENTIAL PRECHECK ===")
    print("MODE = READ_ONLY")
    print("SECRET_VALUES_READ = False")
    print("SECRET_VALUES_PRINTED = False")
    print("PROVIDER_ACTIVATION_PERFORMED = False")
    print("EXTERNAL_DELIVERY_TRIGGERED = False")
    print("NETWORK_USED = False")

    shared = check_shared(os.environ)
    print("SHARED_FIELDS_BEGIN")
    for item in shared:
        print(f"{item.field} | ENV={item.env_name} | CONFIGURED={item.configured}")
    print("SHARED_FIELDS_END")

    selected = []
    if args.channel in ("facebook", "all"):
        selected.append("FACEBOOK")
    if args.channel in ("instagram", "all"):
        selected.append("INSTAGRAM")

    results = []
    for channel in selected:
        result = check_channel(channel, os.environ)
        results.append(result)
        print(f"{channel}_FIELDS_BEGIN")
        for item in result.fields:
            print(
                f"{item.field} | ENV={item.env_name} | "
                f"CONFIGURED={item.configured}"
            )
        print(f"{channel}_FIELDS_END")
        print(f"{channel}_READY = {result.ready}")

    shared_ready = all(item.configured for item in shared)
    channel_ready = all(result.ready for result in results)
    overall_ready = shared_ready and channel_ready

    print(f"SHARED_READY = {shared_ready}")
    print(f"OVERALL_READY = {overall_ready}")

    if overall_ready:
        print("LIVE_CREDENTIAL_PRECHECK = PASS")
        return 0

    print("LIVE_CREDENTIAL_PRECHECK = BLOCKED")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
