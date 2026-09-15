from flask import current_app, jsonify

from src.foundations.phase22_operations_read_model import (
    build_provider_health_view,
    build_campaign_canary_view,
    build_delivery_view,
    build_human_review_queue,
)


def _cfg(name, default):
    return current_app.config.get(name, default)


def register_phase22_routes(app):
    @app.get("/api/phase22/provider-health")
    def phase22_provider_health():
        return jsonify(build_provider_health_view(_cfg("PHASE22_PROVIDER_HEALTH", [])))

    @app.get("/api/phase22/campaign-windows")
    def phase22_campaign_windows():
        return jsonify(build_campaign_canary_view(_cfg("PHASE22_CAMPAIGN_WINDOWS", [])))

    @app.get("/api/phase22/deliveries")
    def phase22_deliveries():
        return jsonify(build_delivery_view(_cfg("PHASE22_DELIVERIES", [])))

    @app.get("/api/phase22/human-review")
    def phase22_human_review():
        return jsonify(build_human_review_queue(_cfg("PHASE22_DELIVERIES", [])))

    @app.get("/api/phase22/receipts")
    def phase22_receipts():
        return jsonify({
            "items": _cfg("PHASE22_RECEIPTS", []),
            "execution_authority": "NONE",
        })

    @app.get("/api/phase22/audit")
    def phase22_audit():
        return jsonify({
            "items": _cfg("PHASE22_AUDIT_EVENTS", []),
            "execution_authority": "NONE",
        })

    return app
