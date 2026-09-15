from executive_advisory_request import normalize_advisory_request
r=normalize_advisory_request({"request_id":"r1","question":" Improve ROAS ","scope":"Campaign"})
assert r["question"]=="improve roas" and r["scope"]=="campaign"
print("EI_8132_REQUEST_GATE_PASS = True")