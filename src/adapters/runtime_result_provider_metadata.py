def bind_result_provider_metadata(*,provider,model,configuration_ref,context_provider,context_model,context_configuration_ref):
    match=(provider==context_provider and model==context_model and configuration_ref==context_configuration_ref)
    return {"provider":provider,"model":model,"configuration_ref":configuration_ref,"metadata_match":match,"read_only":True}
