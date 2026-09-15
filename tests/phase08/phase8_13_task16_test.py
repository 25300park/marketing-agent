from src.foundations.executive_strategic_advisory_read_model import build_strategic_advisory_read_model
r=build_strategic_advisory_read_model([{"advisory_id":"a1","readiness":"READY","confidence":.8}])
assert r["summary"]["total_advisories"]==1 and r["summary"]["ready_advisories"]==1
print("EI_81316_READ_MODEL_GATE_PASS = True")