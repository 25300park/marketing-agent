from copy import deepcopy
def build_qa_queue_console(items,*,role):
    ok=str(role).upper()=="QA"
    return {"console_state":"READY" if ok else "DENIED","items":deepcopy(items or []),"authority_scope":"QA_ONLY","cross_role_authority":False}
