from executive_strategic_option import build_strategic_option
r=build_strategic_option(option_id="o1",title="Maintain",description="Review only",action_scope="REVIEW_ONLY",assumptions={})
assert r["state"]=="DRAFT"
try:
 build_strategic_option(option_id="o2",title="x",description="x",action_scope="CHANGE_BUDGET",assumptions={}); raise AssertionError()
except ValueError: pass
print("EI_844_OPTION_GATE_PASS = True")