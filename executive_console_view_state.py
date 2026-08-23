from copy import deepcopy
def build_console_view_state(*,view_id,route,filters,selected_panel):
    return {"view_id":str(view_id),"route":str(route),"filters":deepcopy(filters or {}),"selected_panel":selected_panel,"ui_state_only":True,"business_state_mutation":False,"governance_authority":"NONE"}
