from copy import deepcopy
def build_campaign_operations_console(campaigns):
    return {"console_state":"READY","campaigns":deepcopy(campaigns or []),"direct_state_mutation_allowed":False}
