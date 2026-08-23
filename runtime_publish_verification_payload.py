def verify_published_payload_fingerprint(*,expected_payload_fingerprint,observed_payload_fingerprint):
    return {"payload_match":bool(expected_payload_fingerprint) and expected_payload_fingerprint==observed_payload_fingerprint,"payload_mutation_allowed":False}
