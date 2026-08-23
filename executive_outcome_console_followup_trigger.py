def build_followup_trigger_view(*,trigger,reason,source_state):
    return {"trigger":str(trigger).upper(),"reason":str(reason),"source_state":str(source_state),"execution_authority":"NONE","read_only":True}
