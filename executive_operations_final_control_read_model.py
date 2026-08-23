from copy import deepcopy
def build_final_control_read_model(data):
    return {"phase_status":deepcopy((data or {}).get("phase_status",{})),"mode":"FINAL_CONTROL_PLANE_READ_ONLY","operational_write_authority":False,"new_operational_authority":False}
