def build_database_credential_boundary(*,credential_ref,environment,scope,plaintext_allowed):
    valid=bool(credential_ref) and str(environment).lower()=="production" and str(scope).upper()=="DATABASE" and plaintext_allowed is False
    return {"credential_ref":credential_ref,"boundary_state":"READY" if valid else "BLOCKED","plaintext_persistence_allowed":False,"secret_export_allowed":False}
