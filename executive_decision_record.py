from copy import deepcopy
DECISION_RECORD_VERSION = "EXECUTIVE_DECISION_RECORD/v1"

def build_decision_record(*, decision_id, portfolio_item_id, decision_state, expected_outcomes, evidence_refs, decided_at):
    if not decision_id:
        raise ValueError("DECISION_ID_REQUIRED")
    return {
        "decision_id": str(decision_id),
        "portfolio_item_id": str(portfolio_item_id),
        "decision_state": str(decision_state or "UNKNOWN").upper(),
        "expected_outcomes": deepcopy(expected_outcomes or {}),
        "evidence_refs": sorted(set(deepcopy(evidence_refs or []))),
        "decided_at": decided_at,
        "execution_authority": "HUMAN_ONLY",
    }
