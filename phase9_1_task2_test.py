from executive_console_session import build_console_session
r=build_console_session(session_id="s1",user_id="u1",role="CEO",issued_at="2026-08-23T20:00:00",expires_at="2026-08-23T22:00:00")
assert r["session_state"]=="ACTIVE" and r["mode"]=="READ_ONLY"
print("P91_TASK_02_SESSION = PASS")