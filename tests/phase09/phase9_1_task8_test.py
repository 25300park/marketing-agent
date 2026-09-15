from executive_console_widget import build_console_widget
r=build_console_widget(widget_id="w1",widget_type="KPI",source_key="phase8.kpi",read_only=True)
assert r["read_only"] is True and r["source_key"]=="phase8.kpi"
print("P91_TASK_08_WIDGET = PASS")