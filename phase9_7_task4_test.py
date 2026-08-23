from executive_human_decision_console_selected_option import build_selected_option_view
r=build_selected_option_view(option_id="o1",label="Increase Budget",selected=True)
assert r["selected"] is True and r["option_id"]=="o1"
print("P97_TASK_04_SELECTED_OPTION = PASS")