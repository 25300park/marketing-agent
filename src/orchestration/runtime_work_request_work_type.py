from src.foundations.runtime_work_type_registry_contracts import ALLOWED_WORK_TYPES
def bind_work_type(work_type):
    w=str(work_type or "").upper()
    return {"work_type":w,"binding_state":"VALID" if w in set(ALLOWED_WORK_TYPES) else "BLOCKED"}
