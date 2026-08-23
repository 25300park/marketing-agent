def validate_credential_availability(*,credential_ref,required,reference_exists,resolver_available,secret_available):
    if required and not reference_exists: state="MISSING"
    elif not resolver_available: state="BLOCKED"
    elif required and not secret_available: state="MISSING"
    else: state="VALID"
    return {"credential_ref":credential_ref,"availability_state":state}
