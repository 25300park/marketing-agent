from executive_portfolio_safety import *
from executive_portfolio_determinism import *
assert evaluate_portfolio_safety({"item_id":"a"})["safety_status"]=="SAFE"
assert evaluate_portfolio_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_portfolio_authority(["READ_EXECUTIVE_PORTFOLIO","EXECUTE_OPTIMIZATION"])["authority_status"]=="BLOCKED"
a={"item_id":"a","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"item_id":"a"}
assert build_portfolio_fingerprint(a)==build_portfolio_fingerprint(b)
print("EI_8518_SAFETY_DETERMINISM_REGRESSION_HOOK_GATE_PASS = True")