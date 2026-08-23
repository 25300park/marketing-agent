from executive_manual_adoption_record import build_manual_adoption_record
r=build_manual_adoption_record(adoption_id="a1",proposal_id="p1",executed_by_role="CEO",executed_at="2026-08-23",evidence_refs=["b","a","a"])
assert r["execution_origin"]=="HUMAN_MANUAL" and r["evidence_refs"]==["a","b"]
print("EI_8102_ADOPTION_RECORD_GATE_PASS = True")