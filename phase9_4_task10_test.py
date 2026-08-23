from executive_advisory_console_similar_cases import build_similar_case_view
r=build_similar_case_view([{"case_id":"c2","similarity":.8},{"case_id":"c1","similarity":.9}])
assert r[0]["case_id"]=="c1"
print("P94_TASK_10_SIMILAR_CASES = PASS")