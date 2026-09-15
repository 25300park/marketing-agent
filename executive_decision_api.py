# -*- coding: utf-8 -*-
"""Phase 8-3 GET-only Executive Decision Intelligence API."""

from copy import deepcopy
from flask import jsonify

from executive_recommendation_snapshot import list_recommendation_snapshots
from src.foundations.executive_decision_read_model import (
    build_executive_decision_summary,
    build_risk_summary,
    build_opportunity_summary,
    build_readiness_distribution,
)


def _decision_rows():
    rows = []
    for snapshot in list_recommendation_snapshots():
        rows.append({
            "decision_id": snapshot.get("decision_id"),
            "recommendation_state": snapshot.get("recommendation"),
            "priority": snapshot.get("priority"),
            "readiness": snapshot.get("readiness"),
            "risk_level": snapshot.get("risk_level", "UNKNOWN"),
            "opportunity_level": snapshot.get("opportunity_level", "UNKNOWN"),
            "confidence": deepcopy(snapshot.get("confidence")),
            "evidence_refs": list(snapshot.get("evidence_refs") or []),
            "lineage_refs": list(snapshot.get("lineage_refs") or []),
            "source_fingerprint": snapshot.get("source_fingerprint"),
        })
    rows.sort(key=lambda x: str(x.get("decision_id") or ""))
    return rows


def _base_payload():
    return {
        "ok": True,
        "mode": "READ_ONLY_ADVISORY",
        "execution_authority": "NONE",
        "approval_authority": "NONE",
        "external_delivery": "FORBIDDEN",
        "mutation_allowed": False,
    }


def register_executive_decision_routes(app):
    if getattr(app, "_phase8_3_executive_decision_routes_registered", False):
        return app

    @app.get("/api/executive-decisions")
    def phase8_3_list_decisions():
        rows = _decision_rows()
        payload = _base_payload()
        payload.update({
            "summary": build_executive_decision_summary(rows),
            "decisions": deepcopy(rows),
        })
        return jsonify(payload)

    @app.get("/api/executive-decisions/<decision_id>")
    def phase8_3_get_decision(decision_id):
        for row in _decision_rows():
            if row.get("decision_id") == decision_id:
                payload = _base_payload()
                payload["decision"] = deepcopy(row)
                return jsonify(payload)
        return jsonify({"ok": False, "error": "DECISION_NOT_FOUND"}), 404

    @app.get("/api/executive-decisions/risks")
    def phase8_3_get_risks():
        payload = _base_payload()
        payload["risks"] = build_risk_summary(_decision_rows())
        return jsonify(payload)

    @app.get("/api/executive-decisions/opportunities")
    def phase8_3_get_opportunities():
        payload = _base_payload()
        payload["opportunities"] = build_opportunity_summary(_decision_rows())
        return jsonify(payload)

    @app.get("/api/executive-decisions/recommendations")
    def phase8_3_get_recommendations():
        payload = _base_payload()
        payload["recommendations"] = list_recommendation_snapshots()
        return jsonify(payload)

    @app.get("/api/executive-decisions/readiness")
    def phase8_3_get_readiness():
        payload = _base_payload()
        payload["readiness"] = build_readiness_distribution(_decision_rows())
        return jsonify(payload)

    @app.get("/api/executive-decisions/lineage/<decision_id>")
    def phase8_3_get_lineage(decision_id):
        for row in _decision_rows():
            if row.get("decision_id") == decision_id:
                payload = _base_payload()
                payload["lineage"] = {
                    "decision_id": decision_id,
                    "lineage_refs": list(row.get("lineage_refs") or []),
                    "source_fingerprint": row.get("source_fingerprint"),
                    "upstream_mutation_allowed": False,
                }
                return jsonify(payload)
        return jsonify({"ok": False, "error": "DECISION_NOT_FOUND"}), 404

    app._phase8_3_executive_decision_routes_registered = True
    return app
