from executive_advisory_assumption_check import check_advisory_assumptions
r=check_advisory_assumptions([{"assumption_id":"a","state":"CONFIRMED"},{"assumption_id":"b","state":"CONFIRMED"}])
assert r["assumption_state"]=="VALIDATED" and r["confirmed_count"]==2
print("EI_8144_ASSUMPTION_GATE_PASS = True")