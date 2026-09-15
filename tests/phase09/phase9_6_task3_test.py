from executive_decision_prep_console_context import build_decision_context_view
r=build_decision_context_view(context_id="c1",summary="Campaign underperformance",scope=["Meta","BGC"])
assert r["context_id"]=="c1" and r["scope"]==["BGC","Meta"]
print("P96_TASK_03_CONTEXT = PASS")