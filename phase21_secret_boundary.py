# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy
import re

PHASE21_SECRET_BOUNDARY_VERSION = "PHASE21_SECRET_BOUNDARY/v1"

_FORBIDDEN_KEYS = {
    "password",
    "secret",
    "token",
    "api_key",
    "authorization",
    "cookie",
    "private_key",
}

_OPAQUE_CREDENTIAL_REF = re.compile(r"^credref:[A-Za-z0-9._:-]{3,128}$")


def scan_for_secret_exposure(payload) -> dict:
    if payload in ({}, [], None, ""):
        return {
            "version": PHASE21_SECRET_BOUNDARY_VERSION,
            "safe": False,
            "state": "BLOCKED",
            "reason": "EMPTY_PAYLOAD_NOT_SAFE",
            "violations": [],
        }

    violations = []

    def walk(value, path="$"):
        if isinstance(value, dict):
            for key, child in value.items():
                key_text = str(key)
                key_norm = key_text.strip().lower()

                if key_norm in _FORBIDDEN_KEYS:
                    violations.append({
                        "path": f"{path}.{key_text}",
                        "reason": "FORBIDDEN_SECRET_KEY",
                    })
                    continue

                if key_norm == "credential_ref":
                    ref = str(child or "")
                    if not _OPAQUE_CREDENTIAL_REF.fullmatch(ref):
                        violations.append({
                            "path": f"{path}.{key_text}",
                            "reason": "UNSAFE_CREDENTIAL_REFERENCE",
                        })
                        continue

                walk(child, f"{path}.{key_text}")

        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, f"{path}[{index}]")

    walk(deepcopy(payload))

    if violations:
        priority_reason = (
            "UNSAFE_CREDENTIAL_REFERENCE"
            if any(v["reason"] == "UNSAFE_CREDENTIAL_REFERENCE" for v in violations)
            else "SECRET_EXPOSURE_DETECTED"
        )
        return {
            "version": PHASE21_SECRET_BOUNDARY_VERSION,
            "safe": False,
            "state": "BLOCKED",
            "reason": priority_reason,
            "violations": violations,
        }

    return {
        "version": PHASE21_SECRET_BOUNDARY_VERSION,
        "safe": True,
        "state": "SAFE",
        "reason": "NO_SECRET_EXPOSURE",
        "violations": [],
    }
