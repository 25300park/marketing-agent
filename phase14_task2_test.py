from production_security_role_registry import build_role_permission_registry
r=build_role_permission_registry({
"CEO":["CEO_APPROVE","READ_RUNTIME"],
"QA":["QA_DECIDE","READ_RUNTIME"],
"PUBLISHER":["PUBLISH_GATE","READ_RUNTIME"],
"ADMIN":["ADMIN_ACCESS","READ_RUNTIME"],
"OPERATOR":["READ_RUNTIME"],
"VIEWER":["READ_RUNTIME"],
"SYSTEM_RUNTIME":["RUNTIME_EXECUTE"]
})
assert r["registry_ready"] is True and r["immutable"] is True
print("PHASE14_TASK_02_ROLE_REGISTRY = PASS")