from src.orchestration.runtime_execution_context_metadata import bind_execution_metadata
r=bind_execution_metadata(execution_mode="INTERNAL_RUNTIME",provider="gemini",model="gemini-3.6-flash",configuration_ref="cfg1")
assert r["metadata_read_only"] is True and r["execution_mode"]=="INTERNAL_RUNTIME"
print("P107_TASK_14_METADATA = PASS")