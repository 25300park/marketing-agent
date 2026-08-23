def verify_side_effects(*,expected_refs,observed_refs):
    e=set(expected_refs or []); o=set(observed_refs or [])
    return {"expected_refs":sorted(e),"observed_refs":sorted(o),"side_effect_state":"VERIFIED" if e==o else "MISMATCH","read_only":True}
