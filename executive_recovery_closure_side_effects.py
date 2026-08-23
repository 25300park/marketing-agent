def assess_side_effect_closure(*,expected_refs,observed_refs):
    e=set(expected_refs or []); o=set(observed_refs or [])
    return {"expected_refs":sorted(e),"observed_refs":sorted(o),"side_effect_state":"ACCEPTABLE" if e==o else "UNACCEPTABLE"}
