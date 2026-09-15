def recheck_agent_availability(state):
    s=str(state or "UNKNOWN").upper()
    return {"availability_state":s,"available":s=="AVAILABLE"}
