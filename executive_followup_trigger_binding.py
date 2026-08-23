TRIGGER_BINDING_VERSION = "EXECUTIVE_FOLLOWUP_TRIGGER_BINDING/v1"

def bind_followup_trigger(*, review_id, followup_trigger, source_case_id):
    return {
        "review_id":str(review_id),
        "followup_trigger":str(followup_trigger or "UNKNOWN").upper(),
        "source_case_id":str(source_case_id),
    }
