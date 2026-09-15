from src.foundations.executive_controlled_execution_contracts import ALLOWED_ACTION_TYPES
def validate_execution_action(action_type):
    a=str(action_type).upper()
    return {"action_type":a,"allowed":a in set(ALLOWED_ACTION_TYPES)}
