from executive_similar_case_matching import score_similar_case
assert score_similar_case(query_terms=["roas","campaign"],case_terms=["roas","campaign"])["match_state"]=="MATCHED"
assert score_similar_case(query_terms=["roas"],case_terms=["cpl"])["match_state"]=="NO_MATCH"
print("EI_8125_MATCHING_GATE_PASS = True")