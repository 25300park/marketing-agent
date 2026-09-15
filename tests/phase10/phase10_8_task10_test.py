from src.adapters.runtime_result_provider_metadata import bind_result_provider_metadata
r=bind_result_provider_metadata(provider="gemini",model="gemini-3.6-flash",configuration_ref="cfg1",context_provider="gemini",context_model="gemini-3.6-flash",context_configuration_ref="cfg1")
assert r["metadata_match"] is True and r["read_only"] is True
print("P108_TASK_10_PROVIDER = PASS")