from executive_policy_version_registry import PolicyVersionRegistry
r=PolicyVersionRegistry();r.register("pol1","v1",{"status":"closed"});r.register("pol1","v1",{"status":"closed"});assert len(r.list())==1
print("EI_8113_VERSION_REGISTRY_GATE_PASS = True")