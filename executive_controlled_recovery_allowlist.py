from src.foundations.executive_controlled_recovery_contracts import ALLOWED_RECOVERY_TYPES
def validate_recovery_type(recovery_type):
    r=str(recovery_type).upper()
    return {"recovery_type":r,"allowed":r in set(ALLOWED_RECOVERY_TYPES)}
