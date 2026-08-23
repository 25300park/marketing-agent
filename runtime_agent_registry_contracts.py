CANONICAL_AGENTS=("AGENT.CMO","AGENT.STRATEGY","AGENT.DATA","AGENT.ADS","AGENT.CONTENT","AGENT.COPY","AGENT.DESIGN","AGENT.YOUTUBE","AGENT.QA","AGENT.PUBLISHER")
def validate_runtime_agent(agent_id):
    a=str(agent_id or "").upper()
    return {"agent_id":a,"allowed":a in set(CANONICAL_AGENTS)}
