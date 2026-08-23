from copy import deepcopy
def build_existing_agent_source(*,agent_id,existing_source_ref,runtime_target,service_ref):
    return {"agent_id":str(agent_id).upper(),"existing_source_ref":str(existing_source_ref),"runtime_target":str(runtime_target),"service_ref":str(service_ref),"existing_agent":True,"adapter_only":True}
