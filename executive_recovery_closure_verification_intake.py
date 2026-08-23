def build_recovery_verification_intake(*,verification_state):
    state=str(verification_state or "UNKNOWN").upper()
    valid=state in ("RECOVERY_VERIFIED","ROLLBACK_VERIFIED","RECOVERY_RESULT_MISMATCH")
    return {"verification_state":state,"intake_state":"VALID" if valid else "BLOCKED"}
