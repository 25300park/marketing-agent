# -*- coding: utf-8 -*-
"""Phase 8-3 recursive data safety validation for executive decision payloads."""

_SENSITIVE_KEYS = {
    "api_key",
    "apikey",
    "access_token",
    "token",
    "password",
    "credential",
    "credentials",
    "authorization",
    "auth_header",
    "secret",
    "client_secret",
    "email",
    "phone",
    "phone_number",
    "mobile",
    "customer_name",
    "full_name",
}


def _scan(value, path="root"):
    violations = []

    if isinstance(value, dict):
        for key in sorted(value.keys(), key=lambda x: str(x)):
            key_text = str(key).strip().lower()
            child_path = f"{path}.{key}"
            if key_text in _SENSITIVE_KEYS:
                violations.append({
                    "path": child_path,
                    "type": "SENSITIVE_FIELD",
                })
            violations.extend(_scan(value[key], child_path))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            violations.extend(_scan(item, f"{path}[{index}]"))
    elif isinstance(value, tuple):
        for index, item in enumerate(value):
            violations.extend(_scan(item, f"{path}[{index}]"))

    return violations


def validate_executive_decision_payload(payload):
    data = dict(payload or {})
    violations = _scan(data)

    if not data:
        return {
            "safe": False,
            "readiness": "UNKNOWN",
            "violations": [],
            "reason": "empty payload cannot be promoted",
            "execution_authority": "NONE",
            "approval_authority": "NONE",
        }

    if violations:
        return {
            "safe": False,
            "readiness": "BLOCKED",
            "violations": violations,
            "reason": "sensitive or unnecessary personal data detected",
            "execution_authority": "NONE",
            "approval_authority": "NONE",
        }

    return {
        "safe": True,
        "readiness": "READY",
        "violations": [],
        "reason": "payload passed recursive safety validation",
        "execution_authority": "NONE",
        "approval_authority": "NONE",
    }
