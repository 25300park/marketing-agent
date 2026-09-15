from operations_console_ceo import build_ceo_approval_console
r=build_ceo_approval_console([{"item_id":"c1","state":"PENDING"}],role="CEO")
assert r["console_state"]=="READY" and r["authority_scope"]=="CEO_ONLY"
print("PHASE16_TASK_07_CEO = PASS")