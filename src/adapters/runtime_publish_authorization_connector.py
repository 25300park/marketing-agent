def recheck_connector_and_credential(*,connector_ready,credential_ref,target_supported):
    valid=bool(connector_ready) and bool(credential_ref) and bool(target_supported)
    return {"readiness_valid":valid,"credential_ref_present":bool(credential_ref),"secret_material_captured":False,"connector_mutation_allowed":False}
