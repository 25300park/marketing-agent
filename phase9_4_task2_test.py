from executive_advisory_console_summary import build_advisory_summary_view
r=build_advisory_summary_view(total=4,ready=2,blocked=1,critical=1)
assert r["total"]==4 and r["ready"]==2
print("P94_TASK_02_SUMMARY = PASS")