from src.orchestration.runtime_result_normalization import normalize_agent_output
r=normalize_agent_output({"type":"content_draft","content":{"title":"x"}})
assert r["normalized"] is True and r["output_type"]=="content_draft"
print("P108_TASK_06_NORMALIZATION = PASS")