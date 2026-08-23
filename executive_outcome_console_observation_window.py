def build_outcome_observation_window(*,start_at,end_at,label):
    return {"start_at":start_at,"end_at":end_at,"label":str(label),"read_only":True}
