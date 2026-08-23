from copy import deepcopy
OPTION_VERSION = "EXECUTIVE_STRATEGIC_OPTION/v1"

FORBIDDEN_ACTION_TOKENS = ("EXECUTE","APPROVE","PUBLISH","ACTIVATE","CHANGE_BUDGET","CHANGE_PROVIDER")

def build_strategic_option(*, option_id, title, description, action_scope, assumptions):
    scope = str(action_scope or "").upper()
    if any(token in scope for token in FORBIDDEN_ACTION_TOKENS):
        raise ValueError("STRATEGIC_OPTION_EXECUTION_AUTHORITY_FORBIDDEN")
    return {
        "option_id": str(option_id),
        "title": str(title),
        "description": str(description),
        "action_scope": scope,
        "assumptions": deepcopy(assumptions or {}),
        "state": "DRAFT",
    }
