from copy import deepcopy
def build_agent_status_console(agents):
    return {"console_state":"READY","agents":deepcopy(agents or []),"new_agent_creation_allowed":False,"source_of_truth":"EXISTING_AGENT_REGISTRY"}
