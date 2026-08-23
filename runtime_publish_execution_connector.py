def resolve_existing_connector(*,connector_ref,connector_type,existing_connector,available,target_supported):
    valid=bool(connector_ref) and bool(connector_type) and bool(existing_connector) and bool(available) and bool(target_supported)
    return {"connector_ref":connector_ref,"connector_type":connector_type,"resolved":valid,"available":bool(available),"target_supported":bool(target_supported),"new_connector_engine_created":False,"new_delivery_engine_created":False}
