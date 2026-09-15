from executive_console_user_context import build_console_user_context
r=build_console_user_context(user_id="u1",display_label="CEO",role="CEO",scope=["executive"])
assert r["role"]=="CEO" and r["scope"]==["executive"]
print("P91_TASK_03_USER_CONTEXT = PASS")