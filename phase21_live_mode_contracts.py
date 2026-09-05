# -*- coding: utf-8 -*-

PHASE21_LIVE_MODE_CONTRACT_VERSION = "PHASE21_LIVE_MODE_CONTRACT/v1"

LIVE_MODES = ("MOCK", "CANARY", "LIVE")

LIVE_CONTROL_STATES = (
    "DISABLED",
    "CANARY_READY",
    "CANARY_ACTIVE",
    "LIVE_READY",
    "LIVE_ACTIVE",
    "KILLED",
    "ROLLBACK_REQUIRED",
    "UNKNOWN",
)

_MODE_RANK = {
    "MOCK": 0,
    "CANARY": 1,
    "LIVE": 2,
}

def validate_mode_transition(current_mode: str, target_mode: str, human_authorized: bool) -> dict:
    if current_mode not in LIVE_MODES or target_mode not in LIVE_MODES:
        return {
            "allowed": False,
            "reason": "UNKNOWN_MODE",
            "current_mode": current_mode,
            "target_mode": target_mode,
        }

    if current_mode == target_mode:
        return {
            "allowed": True,
            "reason": "NO_ELEVATION",
            "current_mode": current_mode,
            "target_mode": target_mode,
        }

    if current_mode == "LIVE" and target_mode == "CANARY":
        return {
            "allowed": False,
            "reason": "ROLLBACK_CONTRACT_REQUIRED",
            "current_mode": current_mode,
            "target_mode": target_mode,
        }

    if current_mode == "LIVE" and target_mode == "MOCK":
        return {
            "allowed": False,
            "reason": "ROLLBACK_CONTRACT_REQUIRED",
            "current_mode": current_mode,
            "target_mode": target_mode,
        }

    if current_mode == "MOCK" and target_mode == "LIVE":
        return {
            "allowed": False,
            "reason": "CANARY_REQUIRED_BEFORE_LIVE",
            "current_mode": current_mode,
            "target_mode": target_mode,
        }

    if _MODE_RANK[target_mode] > _MODE_RANK[current_mode] and not human_authorized:
        return {
            "allowed": False,
            "reason": "HUMAN_AUTHORIZATION_REQUIRED",
            "current_mode": current_mode,
            "target_mode": target_mode,
        }

    return {
        "allowed": True,
        "reason": "AUTHORIZED_TRANSITION",
        "current_mode": current_mode,
        "target_mode": target_mode,
    }
