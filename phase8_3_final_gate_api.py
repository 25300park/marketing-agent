# -*- coding: utf-8 -*-
"""GET-only Phase 8-3 Final Gate API."""

from flask import jsonify
from phase8_3_final_gate_store import list_final_gate_evidence


def register_phase8_3_final_gate_routes(app):
    if getattr(app, "_phase8_3_final_gate_routes_registered", False):
        return app

    @app.get("/api/executive-decisions/final-gate")
    def phase8_3_final_gate_get():
        items = list_final_gate_evidence()
        latest = items[-1] if items else None
        return jsonify({
            "ok": True,
            "mode": "READ_ONLY_ADVISORY",
            "final_gate": latest,
            "execution_authority": "NONE",
            "approval_authority": "NONE",
            "external_delivery": "FORBIDDEN",
            "mutation_allowed": False,
        })

    app._phase8_3_final_gate_routes_registered = True
    return app
