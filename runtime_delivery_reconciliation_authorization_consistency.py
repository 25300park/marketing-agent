def verify_authorization_scope_consistency(*,authorized_target,verified_target,authorized_channel,verified_channel,authorized_payload_fingerprint,verified_payload_fingerprint):
    valid=(bool(authorized_target) and str(authorized_target).upper()==str(verified_target).upper() and bool(authorized_channel) and str(authorized_channel).upper()==str(verified_channel).upper() and bool(authorized_payload_fingerprint) and authorized_payload_fingerprint==verified_payload_fingerprint)
    return {"authorization_scope_consistent":valid,"out_of_scope_closure_allowed":False}
