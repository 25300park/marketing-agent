from executive_adoption_window import build_adoption_window
r=build_adoption_window(window_id="w1",start_at="2026-08-24",end_at="2026-08-25",owner_role="CEO")
assert r["window_state"]=="PLANNED" and r["execution_mode"]=="MANUAL_ONLY"
print("EI_894_WINDOW_GATE_PASS = True")