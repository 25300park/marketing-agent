from pathlib import Path

from flask import Flask

from src.foundations.phase22_operations_read_model import (
    build_provider_health_view,
    build_campaign_canary_view,
    build_delivery_view,
    build_human_review_queue,
)
from src.api.phase22_api import register_phase22_routes


def test_read_model_provider_health_is_secret_safe():
    view = build_provider_health_view(
        [
            {
                "provider": "META",
                "channel": "FACEBOOK",
                "state": "HEALTHY",
                "credential_ref": "credref:meta-page-001",
                "token": "raw-secret-token",
            }
        ]
    )
    assert view["items"][0]["provider"] == "META"
    assert view["items"][0]["channel"] == "FACEBOOK"
    assert "raw-secret-token" not in repr(view)


def test_campaign_canary_view_exposes_count_and_budget_without_authority_elevation():
    view = build_campaign_canary_view(
        [
            {
                "window_id": "window-001",
                "campaign_id": "campaign-001",
                "status": "ACTIVE",
                "max_publish_count": 5,
                "used_publish_count": 2,
                "budget_ceiling": 100.0,
                "used_budget": 25.0,
            }
        ]
    )
    item = view["items"][0]
    assert item["remaining_publish_count"] == 3
    assert item["remaining_budget"] == 75.0
    assert item["execution_authority"] == "NONE"


def test_delivery_view_and_human_review_queue():
    deliveries = [
        {
            "delivery_intent_id": "delivery-001",
            "campaign_id": "campaign-001",
            "provider": "META",
            "channel": "FACEBOOK",
            "status": "SUCCEEDED",
            "provider_reference": "post-001",
        },
        {
            "delivery_intent_id": "delivery-002",
            "campaign_id": "campaign-001",
            "provider": "META",
            "channel": "INSTAGRAM",
            "status": "UNKNOWN_EXTERNAL_OUTCOME",
            "requires_reconciliation": True,
        },
    ]

    delivery_view = build_delivery_view(deliveries)
    queue = build_human_review_queue(deliveries)

    assert len(delivery_view["items"]) == 2
    assert len(queue) == 1
    assert queue[0]["delivery_intent_id"] == "delivery-002"
    assert queue[0]["execution_authority"] == "NONE"


def test_phase22_get_routes_exist_and_forbidden_authority_routes_do_not():
    app = Flask(__name__)
    register_phase22_routes(app)
    client = app.test_client()

    expected_gets = [
        "/api/phase22/provider-health",
        "/api/phase22/campaign-windows",
        "/api/phase22/deliveries",
        "/api/phase22/human-review",
        "/api/phase22/receipts",
        "/api/phase22/audit",
    ]

    for path in expected_gets:
        response = client.get(path)
        assert response.status_code == 200, (path, response.status_code)
        payload = response.get_json()
        assert isinstance(payload, (dict, list))

    forbidden_posts = [
        "/api/phase22/live/enable",
        "/api/phase22/window/extend",
        "/api/phase22/budget/increase",
        "/api/phase22/approval/bypass",
        "/api/phase22/kill-switch/auto-clear",
    ]

    for path in forbidden_posts:
        response = client.post(path, json={})
        assert response.status_code in (404, 405), (path, response.status_code)


def test_phase22_routes_do_not_expose_secret_values():
    app = Flask(__name__)
    app.config["PHASE22_PROVIDER_HEALTH"] = [
        {
            "provider": "META",
            "channel": "FACEBOOK",
            "state": "HEALTHY",
            "credential_ref": "credref:meta-page-001",
            "authorization": "Bearer raw-secret-token",
        }
    ]
    register_phase22_routes(app)
    client = app.test_client()

    response = client.get("/api/phase22/provider-health")
    assert response.status_code == 200
    assert "raw-secret-token" not in response.get_data(as_text=True)


def test_workspace_static_panel_has_no_authority_elevation_controls():
    workspace = Path("workspace.html")
    assert workspace.exists(), "workspace.html missing"

    text = workspace.read_text(encoding="utf-8", errors="ignore")
    assert "Phase 22" in text or "PHASE 22" in text or "phase22" in text.lower()

    lowered = text.lower()
    forbidden_ui_markers = [
        "enable live",
        "auto publish",
        "qa bypass",
        "ceo bypass",
        "approval bypass",
        "auto-clear kill",
    ]
    for marker in forbidden_ui_markers:
        assert marker not in lowered, marker


if __name__ == "__main__":
    test_read_model_provider_health_is_secret_safe()
    test_campaign_canary_view_exposes_count_and_budget_without_authority_elevation()
    test_delivery_view_and_human_review_queue()
    test_phase22_get_routes_exist_and_forbidden_authority_routes_do_not()
    test_phase22_routes_do_not_expose_secret_values()
    test_workspace_static_panel_has_no_authority_elevation_controls()
    print("PHASE22_TASK13 = PASS")
