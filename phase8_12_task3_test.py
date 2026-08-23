from executive_governance_query import normalize_governance_query
assert normalize_governance_query({"query":" ROAS ","scope":"Campaign"})["query_state"]=="VALID"
assert normalize_governance_query({"query":" "})["query_state"]=="INVALID"
print("EI_8123_QUERY_GATE_PASS = True")