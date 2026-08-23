from executive_operations_final_control_control_plane import build_final_control_plane
r=build_final_control_plane(phase_inventory={"complete":True},lineage={"lineage_state":"VALID"},authority={"authority_state":"VALID"},immutability={"immutability_state":"VALID"})
assert r["mode"]=="INTEGRATION_ONLY" and r["new_operational_authority"] is False
print("P919_TASK_10_CONTROL_PLANE = PASS")