# -*- coding: utf-8 -*-
from __future__ import annotations

from flask import jsonify

PHASE21_API_VERSION = "PHASE21_GET_ONLY_ADMIN_API/v1"


def _base_payload(kind: str, data=None):
    return {
        "ok": True,
        "version": PHASE21_API_VERSION,
        "kind": kind,
        "mode": "READ_ONLY_OPERATIONAL",
        "mutation_allowed": False,
        "execution_authority": "NONE",
        "approval_authority": "HUMAN_ONLY",
        "external_delivery": "NO_EXTERNAL_DELIVERY",
        "data": data if data is not None else {},
    }


def register_phase21_routes(app):
    @app.get("/api/phase21/live-state")
    def phase21_live_state():
        return jsonify(_base_payload("LIVE_STATE", {
            "delivery_mode": "MOCK",
            "live_control_state": "DISABLED",
        }))

    @app.get("/api/phase21/readiness")
    def phase21_readiness():
        return jsonify(_base_payload("READINESS", {
            "state": "BLOCKED",
            "reason": "LIVE_NOT_HUMAN_ACTIVATED",
        }))

    @app.get("/api/phase21/authorization")
    def phase21_authorization():
        return jsonify(_base_payload("AUTHORIZATION", {
            "state": "NOT_REQUESTED",
            "authorized": False,
        }))

    @app.get("/api/phase21/allowlist")
    def phase21_allowlist():
        return jsonify(_base_payload("ALLOWLIST", {
            "entries": [],
        }))

    @app.get("/api/phase21/provider-capability")
    def phase21_provider_capability():
        return jsonify(_base_payload("PROVIDER_CAPABILITY", {
            "providers": [],
        }))

    @app.get("/api/phase21/kill-switch")
    def phase21_kill_switch():
        return jsonify(_base_payload("KILL_SWITCH", {
            "state": "DISABLED",
            "active": False,
        }))

    @app.get("/api/phase21/receipts")
    def phase21_receipts():
        return jsonify(_base_payload("RECEIPTS", {
            "receipts": [],
        }))

    @app.get("/api/phase21/audit")
    def phase21_audit():
        return jsonify(_base_payload("AUDIT", {
            "events": [],
        }))
