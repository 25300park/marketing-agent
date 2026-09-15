from src.adapters.production_secret_provider_mapping import map_provider_credential_reference
r=map_provider_credential_reference(provider="GEMINI",credential_ref="gemini-prod",allowed_providers=["GEMINI"])
assert r["mapping_state"]=="READY"
print("PHASE13_TASK_05_PROVIDER_MAPPING = PASS")