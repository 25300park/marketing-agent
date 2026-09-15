def evaluate_live_enablement(*,global_live_enabled,connector_live_enabled,human_authorized,qa_pass,ceo_approved,publisher_ready):
    if not global_live_enabled or not connector_live_enabled:
        state="DISABLED"
    elif all((human_authorized,qa_pass,ceo_approved,publisher_ready)):
        state="LIVE_ENABLED"
    else:
        state="BLOCKED"
    return {"live_enablement_state":state,"auto_enablement_allowed":False}
