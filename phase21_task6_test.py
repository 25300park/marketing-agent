from pathlib import Path
import tempfile

from phase21_kill_switch import (
    PHASE21_KILL_SWITCH_VERSION,
    KillSwitchStore,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 6 KILL SWITCH ===")

ok(
    PHASE21_KILL_SWITCH_VERSION == "PHASE21_KILL_SWITCH/v1",
    "P21_6_VERSION",
)

with tempfile.TemporaryDirectory() as td:
    path = Path(td) / "phase21_kill_switch.json"

    store = KillSwitchStore(path)

    initial = store.current_kill_switch_state()
    ok(initial["state"] == "DISABLED", "P21_6_INITIAL_DISABLED")

    activated = store.activate_kill_switch(
        reason="provider incident",
        authorized_by="CEO",
        evidence_refs=["EV-KILL-1"],
    )
    ok(activated["state"] == "KILLED", "P21_6_ACTIVATED")
    ok(activated["active"] is True, "P21_6_ACTIVE_TRUE")
    ok(activated["canary_allowed"] is False, "P21_6_CANARY_BLOCKED")
    ok(activated["live_allowed"] is False, "P21_6_LIVE_BLOCKED")
    ok(len(activated["fingerprint"]) == 64, "P21_6_FINGERPRINT_SHA256")

    # Restart/re-instantiation durability.
    restored = KillSwitchStore(path).current_kill_switch_state()
    ok(restored["state"] == "KILLED", "P21_6_RESTART_PRESERVED")
    ok(restored["fingerprint"] == activated["fingerprint"], "P21_6_RESTART_FINGERPRINT")

    retry = KillSwitchStore(path).evaluate_delivery_attempt(mode="CANARY")
    ok(retry["allowed"] is False, "P21_6_RETRY_CANNOT_BYPASS")
    ok(retry["reason"] == "KILL_SWITCH_ACTIVE", "P21_6_RETRY_BLOCK_REASON")

    # Clear without new authorization must fail closed.
    blocked_clear = KillSwitchStore(path).clear_kill_switch(
        new_authorization=None,
        evidence_refs=["EV-KILL-CLEAR-1"],
    )
    ok(blocked_clear["cleared"] is False, "P21_6_CLEAR_WITHOUT_AUTH_BLOCKED")
    ok(blocked_clear["state"] == "KILLED", "P21_6_CLEAR_WITHOUT_AUTH_PRESERVES_KILLED")

    bad_auth = {
        "authorization_id": "AUTH-X",
        "authorized_by": "CEO",
        "authorized_mode": "CANARY",
        "state": "EXPIRED",
        "authorized": False,
    }
    blocked_expired = KillSwitchStore(path).clear_kill_switch(
        new_authorization=bad_auth,
        evidence_refs=["EV-KILL-CLEAR-2"],
    )
    ok(blocked_expired["cleared"] is False, "P21_6_EXPIRED_AUTH_BLOCKED")

    good_auth = {
        "authorization_id": "AUTH-NEW-1",
        "authorized_by": "CEO",
        "authorized_mode": "CANARY",
        "state": "AUTHORIZED",
        "authorized": True,
    }
    cleared = KillSwitchStore(path).clear_kill_switch(
        new_authorization=good_auth,
        evidence_refs=["EV-KILL-CLEAR-3"],
    )
    ok(cleared["cleared"] is True, "P21_6_CLEAR_WITH_NEW_AUTH")
    ok(cleared["state"] == "DISABLED", "P21_6_CLEARED_DISABLED")
    ok(cleared["active"] is False, "P21_6_CLEARED_INACTIVE")

    restored_clear = KillSwitchStore(path).current_kill_switch_state()
    ok(restored_clear["state"] == "DISABLED", "P21_6_CLEAR_DURABLE")

    # Tamper detection must fail closed.
    raw = path.read_text(encoding="utf-8")
    payload = __import__("json").loads(raw)
    payload["reason"] = "TAMPERED_REASON"
    path.write_text(__import__("json").dumps(payload), encoding="utf-8")

    tampered = KillSwitchStore(path).current_kill_switch_state()
    ok(tampered["state"] == "KILLED", "P21_6_TAMPER_FAILS_CLOSED")
    ok(tampered["reason"] == "KILL_SWITCH_STATE_TAMPERED", "P21_6_TAMPER_REASON")

print("PHASE21_TASK6 = PASS")
