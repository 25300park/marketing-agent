def snapshot_connector_readiness(*,connector_ref,connector_type,configured,available,target_supported):
    ready=bool(connector_ref) and bool(connector_type) and bool(configured) and bool(available) and bool(target_supported)
    return {"connector_ref":connector_ref,"connector_type":connector_type,"configured":bool(configured),"available":bool(available),"target_supported":bool(target_supported),"connector_ready":ready,"external_call_performed":False,"connector_mutation_allowed":False}
