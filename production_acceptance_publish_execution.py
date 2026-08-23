def evaluate_external_publish_execution_scenario(*,execution_id,live_enabled,human_authorized,connector_ready,dry_run):
    if not execution_id or not human_authorized or not connector_ready:
        return {"acceptance_state":"FAIL","execution_state":"BLOCKED"}
    if live_enabled:
        state="LIVE_EXECUTION_ELIGIBLE"
    elif dry_run:
        state="DRY_RUN_EXECUTED"
    else:
        state="BLOCKED"
    return {"acceptance_state":"PASS" if state!="BLOCKED" else "FAIL","execution_state":state,"auto_live_enablement":False}
