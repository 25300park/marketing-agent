def bind_external_resource_identity(**kwargs):
    required=("provider_request_id","external_resource_id","external_url","connector_ref","publish_target","publish_channel")
    valid=all(bool(kwargs.get(k)) for k in required)
    return {**kwargs,"binding_state":"VALID" if valid else "BLOCKED","retargeting_allowed":False,"immutable":True}
