from __future__ import annotations

from flask import jsonify, request

from channel_content_adapter_service import (
    ChannelContentAdapterService,
    SUPPORTED_CHANNELS,
)
from channel_content_workflow_bridge_service import (
    ChannelContentWorkflowBridgeService,
)


def _json_response(payload, status=200):
    return jsonify(payload), status


def _extract_master_content(payload):
    if not isinstance(payload, dict):
        raise ValueError("JSON_OBJECT_REQUIRED")

    master = payload.get("master_content")
    if master is None:
        master = payload

    if not isinstance(master, dict):
        raise ValueError("MASTER_CONTENT_REQUIRED")

    return master


def _handoff():
    return {
        "state": "READY_FOR_GOVERNED_REVIEW",
        "requires_qa": True,
        "requires_ceo_approval": True,
        "publisher_gate_required": True,
        "publisher_execution_requested": False,
        "provider_write_requested": False,
    }


def register_channel_content_adapter_routes(app, store=None):
    service = ChannelContentAdapterService()

    @app.get("/api/channel-content/channels")
    def ops002_supported_channels_api():
        return _json_response(
            {
                "ok": True,
                "channels": list(SUPPORTED_CHANNELS),
                "publication_authority": False,
                "provider_write_allowed": False,
            }
        )

    @app.post("/api/channel-content/adapt")
    def ops002_adapt_channel_content_api():
        payload = request.get_json(silent=True) or {}

        try:
            master = _extract_master_content(payload)
            channel = payload.get("channel") or master.get("channel")
            if not channel:
                raise ValueError("CHANNEL_REQUIRED")

            result = service.adapt(master, channel)
            return _json_response(
                {
                    "ok": True,
                    "content": result,
                    "handoff": _handoff(),
                }
            )
        except ValueError as exc:
            return _json_response({"ok": False, "error": str(exc)}, 400)

    @app.post("/api/channel-content/adapt-all")
    def ops002_adapt_all_channel_content_api():
        payload = request.get_json(silent=True) or {}

        try:
            master = _extract_master_content(payload)
            results = service.adapt_all(master)
            return _json_response(
                {
                    "ok": True,
                    "contents": results,
                    "count": len(results),
                    "handoff": _handoff(),
                }
            )
        except ValueError as exc:
            return _json_response({"ok": False, "error": str(exc)}, 400)

    if store is not None:
        bridge = ChannelContentWorkflowBridgeService(store)

        @app.post("/api/content-workflows/<content_id>/channel-content/adapt")
        def ops002_workflow_channel_adapt_api(content_id):
            payload = request.get_json(silent=True) or {}
            try:
                channel = str(payload.get("channel") or "").strip()
                if not channel:
                    raise ValueError("CHANNEL_REQUIRED")
                overrides = payload.get("overrides") or {}
                if not isinstance(overrides, dict):
                    raise ValueError("OVERRIDES_MUST_BE_OBJECT")
                result = bridge.adapt(
                    content_id,
                    channel,
                    overrides=overrides,
                )
                return _json_response(
                    {
                        "ok": True,
                        "content": result,
                        "handoff": _handoff(),
                    }
                )
            except ValueError as exc:
                return _json_response(
                    {"ok": False, "error": str(exc)},
                    400,
                )

        @app.post("/api/content-workflows/<content_id>/channel-content/adapt-all")
        def ops002_workflow_channel_adapt_all_api(content_id):
            payload = request.get_json(silent=True) or {}
            try:
                overrides = payload.get("overrides") or {}
                if not isinstance(overrides, dict):
                    raise ValueError("OVERRIDES_MUST_BE_OBJECT")
                results = bridge.adapt_all(
                    content_id,
                    overrides=overrides,
                )
                return _json_response(
                    {
                        "ok": True,
                        "contents": results,
                        "count": len(results),
                        "handoff": _handoff(),
                    }
                )
            except ValueError as exc:
                return _json_response(
                    {"ok": False, "error": str(exc)},
                    400,
                )
