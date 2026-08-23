SUPERSESSION_VERSION = "EXECUTIVE_POLICY_SUPERSESSION/v1"

def evaluate_supersession(*, current_policy_id, replacement_policy_id, replacement_validated):
    if not replacement_policy_id:
        return {"lifecycle_state":"ACTIVE","superseded_by":None}
    if replacement_validated is not True:
        return {"lifecycle_state":"UNKNOWN","superseded_by":str(replacement_policy_id)}
    return {"lifecycle_state":"SUPERSEDED","superseded_by":str(replacement_policy_id)}
