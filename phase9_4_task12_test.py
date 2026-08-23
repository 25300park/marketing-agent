from executive_advisory_console_comparison import compare_advisories
r=compare_advisories([{"advisory_id":"a1","priority":2,"confidence":.9},{"advisory_id":"a2","priority":1,"confidence":.8}])
assert r[0]["advisory_id"]=="a2"
print("P94_TASK_12_COMPARISON = PASS")