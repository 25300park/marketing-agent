from executive_expected_outcomes import normalize_expected_outcomes
r=normalize_expected_outcomes({"roas":{"baseline":2,"target":3,"direction":"UP","review_period":"30D"}})
assert r[0]["kpi_id"]=="roas" and r[0]["target"]==3
print("EI_863_EXPECTED_OUTCOME_GATE_PASS = True")