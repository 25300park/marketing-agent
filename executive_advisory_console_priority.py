def build_priority_view(*,priority,priority_label,source_state):
    return {"priority":int(priority),"priority_label":str(priority_label).upper(),"source_state":str(source_state),"mutated":False,"read_only":True}
