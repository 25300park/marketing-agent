from copy import deepcopy
def build_ceo_approval_console(items,*,role):
    ok=str(role).upper()=="CEO"
    return {"console_state":"READY" if ok else "DENIED","items":deepcopy(items or []),"authority_scope":"CEO_ONLY","cross_role_authority":False}
