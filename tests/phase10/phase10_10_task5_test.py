from src.orchestration.runtime_qa_agent_resolver import resolve_existing_qa_agent
r=resolve_existing_qa_agent(agent_id="AGENT.QA",service_ref="qa_service",existing_agent=True)
assert r["resolved"] is True
print("P1010_TASK_05_AGENT = PASS")