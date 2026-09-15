from src.common.executive_advisory_validation_request import normalize_validation_request
r=normalize_validation_request({"validation_id":"v1","advisory_id":"a1","decision_question":" Increase ROAS ","scope":"Campaign"})
assert r["decision_question"]=="increase roas" and r["scope"]=="campaign"
print("EI_8142_REQUEST_GATE_PASS = True")