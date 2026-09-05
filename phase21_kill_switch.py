# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

PHASE21_KILL_SWITCH_VERSION = "PHASE21_KILL_SWITCH/v1"


def _canonical_json(value) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _fingerprint(value) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class KillSwitchStore:
    def __init__(self, persistence_path):
        self.path = Path(persistence_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write_state({
                "version": PHASE21_KILL_SWITCH_VERSION,
                "state": "DISABLED",
                "active": False,
                "reason": "NOT_ACTIVATED",
                "authorized_by": None,
                "authorization_id": None,
                "evidence_refs": [],
                "activated_at": None,
                "cleared_at": None,
            })

    def _write_state(self, payload: dict) -> dict:
        body = deepcopy(payload)
        body.pop("fingerprint", None)
        body["fingerprint"] = _fingerprint(body)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(
            json.dumps(body, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp.replace(self.path)
        return deepcopy(body)

    def _read_raw(self) -> dict:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _validated_state(self) -> dict:
        raw = self._read_raw()
        actual = raw.pop("fingerprint", None)
        if not raw or not actual or _fingerprint(raw) != actual:
            return {
                "version": PHASE21_KILL_SWITCH_VERSION,
                "state": "KILLED",
                "active": True,
                "reason": "KILL_SWITCH_STATE_TAMPERED",
                "authorized_by": None,
                "authorization_id": None,
                "evidence_refs": [],
                "activated_at": None,
                "cleared_at": None,
                "fingerprint": None,
                "canary_allowed": False,
                "live_allowed": False,
            }
        raw["fingerprint"] = actual
        raw["canary_allowed"] = not bool(raw.get("active"))
        raw["live_allowed"] = not bool(raw.get("active"))
        return deepcopy(raw)

    def current_kill_switch_state(self) -> dict:
        return self._validated_state()

    def activate_kill_switch(
        self,
        *,
        reason: str,
        authorized_by: str,
        evidence_refs: list[str],
    ) -> dict:
        if not str(reason or "").strip():
            raise ValueError("kill_switch_reason_required")
        if not str(authorized_by or "").strip():
            raise ValueError("authorized_by_required")
        if not evidence_refs:
            raise ValueError("evidence_refs_required")

        payload = {
            "version": PHASE21_KILL_SWITCH_VERSION,
            "state": "KILLED",
            "active": True,
            "reason": str(reason),
            "authorized_by": str(authorized_by),
            "authorization_id": None,
            "evidence_refs": [str(x) for x in evidence_refs],
            "activated_at": _now_iso(),
            "cleared_at": None,
        }
        written = self._write_state(payload)
        written["canary_allowed"] = False
        written["live_allowed"] = False
        return written

    def evaluate_delivery_attempt(self, *, mode: str) -> dict:
        state = self.current_kill_switch_state()
        if state.get("active") or state.get("state") == "KILLED":
            return {
                "allowed": False,
                "reason": "KILL_SWITCH_ACTIVE",
                "mode": mode,
                "state": "KILLED",
            }
        return {
            "allowed": True,
            "reason": "KILL_SWITCH_CLEAR",
            "mode": mode,
            "state": state.get("state", "DISABLED"),
        }

    def clear_kill_switch(
        self,
        *,
        new_authorization: dict | None,
        evidence_refs: list[str],
    ) -> dict:
        current = self.current_kill_switch_state()
        if current.get("state") != "KILLED":
            return {
                **current,
                "cleared": True,
                "reason": "ALREADY_DISABLED",
            }

        auth = dict(new_authorization or {})
        if (
            auth.get("authorized") is not True
            or auth.get("state") != "AUTHORIZED"
            or not auth.get("authorization_id")
            or not auth.get("authorized_by")
        ):
            return {
                **current,
                "cleared": False,
                "reason": "NEW_HUMAN_AUTHORIZATION_REQUIRED",
            }

        if not evidence_refs:
            return {
                **current,
                "cleared": False,
                "reason": "CLEAR_EVIDENCE_REQUIRED",
            }

        payload = {
            "version": PHASE21_KILL_SWITCH_VERSION,
            "state": "DISABLED",
            "active": False,
            "reason": "CLEARED_WITH_NEW_HUMAN_AUTHORIZATION",
            "authorized_by": str(auth["authorized_by"]),
            "authorization_id": str(auth["authorization_id"]),
            "evidence_refs": [str(x) for x in evidence_refs],
            "activated_at": current.get("activated_at"),
            "cleared_at": _now_iso(),
        }
        written = self._write_state(payload)
        written["cleared"] = True
        written["canary_allowed"] = True
        written["live_allowed"] = True
        return written
