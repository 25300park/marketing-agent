def recheck_payload_fingerprint_lock(*,prepared_payload_fingerprint,authorization_payload_fingerprint):
    return {"payload_lock_valid":bool(prepared_payload_fingerprint) and prepared_payload_fingerprint==authorization_payload_fingerprint}
