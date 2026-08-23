from copy import deepcopy
class RuntimeAgentRegistryAPI:
    def __init__(self,agents):
        self._agents={str(x.get("agent_id")).upper():deepcopy(x) for x in (agents or []) if x.get("agent_id")}
    def get_agents(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._agents.items())]}
    def get_agent(self,agent_id):
        r=self._agents.get(str(agent_id).upper())
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"AGENT_NOT_FOUND"}}
    def get_capabilities(self,agent_id):
        r=self._agents.get(str(agent_id).upper())
        return {"ok":True,"data":deepcopy(r.get("supported_work_types",[]))} if r else {"ok":False,"error":{"code":"AGENT_NOT_FOUND"}}
