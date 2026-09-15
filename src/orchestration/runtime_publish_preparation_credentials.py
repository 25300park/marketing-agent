def check_credential_reference(*,credential_ref):
    return {"credential_ref":credential_ref,"credential_ref_present":bool(credential_ref),"secret_material_captured":False}
