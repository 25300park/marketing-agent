def build_scenario_summary_view(*,total_scenarios,total_options,ready_options,blocked_options):
    return {"total_scenarios":int(total_scenarios or 0),"total_options":int(total_options or 0),"ready_options":int(ready_options or 0),"blocked_options":int(blocked_options or 0),"read_only":True}
