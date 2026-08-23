from executive_console_panel import build_console_panel
r=build_console_panel(panel_id="p1",title="Health",panel_type="KPI",widget_ids=["w2","w1"])
assert r["widget_ids"]==["w1","w2"]
print("P91_TASK_07_PANEL = PASS")