def build_agent_provider_metadata(*,provider,model,configuration_ref):
    return {"provider":str(provider),"model":str(model),"configuration_ref":str(configuration_ref),"read_only":True}
