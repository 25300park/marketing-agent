# -*- coding: utf-8 -*-
"""Global/provider LIVE gates and operational activation policy."""
import json, os
from src.foundations.live_publishing_contracts import normalize_activation_state
from src.foundations.publishing_contracts import normalize_channel
from workflow_audit_recovery_service import WorkflowAuditRecoveryService


def _truthy(value):
    return str(value or "").strip().lower() in {"1","true","yes","on"}


class LivePublishingSafetyService:
    def __init__(self, store, environ=None, audit_service=None):
        self.store = store
        self.environ = os.environ if environ is None else environ
        self.audit = audit_service or WorkflowAuditRecoveryService(store)

    def get_activation(self, channel):
        channel = normalize_channel(channel)
        with self.store._connect() as conn:
            row = conn.execute("SELECT * FROM marketing_provider_activation WHERE channel=? LIMIT 1", (channel,)).fetchone()
        if row is None:
            return {"channel": channel, "activation_state": "DISABLED", "canary_targets": []}
        item = dict(row)
        try: item["canary_targets"] = json.loads(item.pop("canary_targets_json", "[]"))
        except Exception: item["canary_targets"] = []
        return item

    def set_activation(self, channel, state, *, promoted_by, promotion_note="", canary_targets=None):
        channel = normalize_channel(channel)
        if channel == "GENERIC":
            raise ValueError("LIVE_GENERIC_FORBIDDEN")
        state = normalize_activation_state(state)
        if str(promoted_by or "").strip().upper() != "CEO":
            raise ValueError("LIVE_PROVIDER_PROMOTION_CEO_REQUIRED")
        targets = sorted({str(x).strip() for x in (canary_targets or []) if str(x).strip()})
        current = self.get_activation(channel)
        current_state = current["activation_state"]
        if state == "PRODUCTION" and current_state != "CANARY":
            raise ValueError("LIVE_PROVIDER_CANARY_REQUIRED")
        if state == "CANARY" and not targets:
            raise ValueError("LIVE_CANARY_TARGET_REQUIRED")
        with self.store._connect() as conn:
            conn.execute("""INSERT INTO marketing_provider_activation(channel,activation_state,canary_targets_json,promoted_by,promotion_note,updated_at)
              VALUES(?,?,?,?,?,?) ON CONFLICT(channel) DO UPDATE SET activation_state=excluded.activation_state,canary_targets_json=excluded.canary_targets_json,promoted_by=excluded.promoted_by,promotion_note=excluded.promotion_note,updated_at=excluded.updated_at""",
              (channel,state,json.dumps(targets,ensure_ascii=False),"CEO",str(promotion_note or ""),self.store._now()))
            conn.commit()
        if state == "CANARY" and current_state != "CANARY":
            event_type = "PROVIDER_CANARY_STARTED"
        elif state == "PRODUCTION" and current_state == "CANARY":
            event_type = "PROVIDER_PRODUCTION_ACTIVATED"
        elif state == "DISABLED" and current_state != "DISABLED":
            event_type = "PROVIDER_LIVE_DISABLED"
        else:
            event_type = "PROVIDER_ACTIVATION_UPDATED"
        self.audit.record_audit(
            entity_type="PUBLISH_PROVIDER",
            entity_id=channel,
            event_type=event_type,
            actor="CEO",
            snapshot={"from_state": current_state, "to_state": state, "canary_targets": targets},
        )
        return self.get_activation(channel)

    def check(self, channel, target_ref):
        channel = normalize_channel(channel)
        if channel == "GENERIC":
            raise ValueError("LIVE_GENERIC_FORBIDDEN")
        if not _truthy(self.environ.get("GLOBAL_LIVE_PUBLISHING_ENABLED", "false")):
            raise ValueError("LIVE_GLOBAL_DISABLED")
        if not _truthy(self.environ.get(f"{channel}_LIVE_ENABLED", "false")):
            raise ValueError("LIVE_PROVIDER_DISABLED")
        activation = self.get_activation(channel)
        state = activation["activation_state"]
        if state == "DISABLED":
            raise ValueError("LIVE_PROVIDER_NOT_ACTIVATED")
        if state == "CANARY":
            targets = set(activation.get("canary_targets") or [])
            env_targets = {x.strip() for x in str(self.environ.get(f"{channel}_CANARY_TARGETS", "")).split(",") if x.strip()}
            allowed = targets | env_targets
            if str(target_ref or "").strip() not in allowed:
                raise ValueError("LIVE_CANARY_TARGET_FORBIDDEN")
        return {"allowed": True, "channel": channel, "activation_state": state, "target_ref": str(target_ref or "")}
