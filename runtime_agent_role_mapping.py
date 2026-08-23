ROLE_MAP={"AGENT.CMO":"CMO","AGENT.STRATEGY":"STRATEGY","AGENT.DATA":"DATA","AGENT.ADS":"ADS","AGENT.CONTENT":"CONTENT","AGENT.COPY":"COPY","AGENT.DESIGN":"DESIGN","AGENT.YOUTUBE":"YOUTUBE","AGENT.QA":"QA","AGENT.PUBLISHER":"PUBLISHER"}
def map_agent_role(agent_id):
    aid=str(agent_id).upper()
    return {"agent_id":aid,"role":ROLE_MAP.get(aid,"UNKNOWN")}
