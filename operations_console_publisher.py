from copy import deepcopy
def build_publisher_queue_console(items,*,role):
    ok=str(role).upper()=="PUBLISHER"
    return {"console_state":"READY" if ok else "DENIED","items":deepcopy(items or []),"authority_scope":"PUBLISHER_ONLY","human_authorization_bypass":False}
