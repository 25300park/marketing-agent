def recheck_execution_payload(*,authorized_payload_fingerprint,execution_payload_fingerprint):
    return {"payload_lock_valid":bool(authorized_payload_fingerprint) and authorized_payload_fingerprint==execution_payload_fingerprint,"payload_mutation_allowed":False}
