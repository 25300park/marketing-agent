from src.orchestration.runtime_publish_authorization_requirement import resolve_publish_authorization_requirement
r=resolve_publish_authorization_requirement(preparation_state="PREPARED")
assert r["authorization_required"] is True and r["authorization_state"]=="PENDING"
print("P1014_TASK_04_REQUIREMENT = PASS")