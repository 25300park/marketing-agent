from executive_console_view_state import build_console_view_state
r=build_console_view_state(view_id="v1",route="/executive",filters={"x":1},selected_panel="p1")
assert r["ui_state_only"] is True and r["business_state_mutation"] is False
print("P91_TASK_10_VIEW_STATE = PASS")