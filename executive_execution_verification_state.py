def verify_execution_state(*,recorded_state,observed_state):
    r=str(recorded_state or "UNKNOWN").upper(); o=str(observed_state or "UNKNOWN").upper()
    return {"recorded_state":r,"observed_state":o,"verification_state":"VERIFIED" if r==o else "MISMATCH","read_only":True}
