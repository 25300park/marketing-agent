from copy import deepcopy
def build_final_control_plane(**sections):
    return {"sections":deepcopy(sections),"mode":"INTEGRATION_ONLY","new_operational_authority":False,"operational_write_authority":False}
