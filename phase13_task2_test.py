from production_secret_registry import build_secret_reference_registry
r=build_secret_reference_registry([
{"credential_ref":"wp-prod","credential_type":"WORDPRESS_TOKEN","environment":"production","scope":"CONNECTOR","required":True},
{"credential_ref":"gemini-prod","credential_type":"GEMINI_API_KEY","environment":"production","scope":"PROVIDER","required":True},
])
assert r["registry_ready"] is True and r["secret_values_stored"] is False
print("PHASE13_TASK_02_REGISTRY = PASS")