def resolve_credential_reference(*,credential_ref,reference_resolvable):
    return {"credential_ref":credential_ref,"credential_resolved":bool(credential_ref) and bool(reference_resolvable),"secret_material_persisted":False}
