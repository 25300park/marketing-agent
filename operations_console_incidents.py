from copy import deepcopy
def build_incident_attention_console(incidents):
    return {"console_state":"READY","incidents":deepcopy(incidents or []),"direct_recovery_execution_allowed":False}
