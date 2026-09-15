def build_connector_capability_model(*,connector,can_publish,can_readback,can_delete,can_update):
    ready=bool(connector) and bool(can_publish) and bool(can_readback)
    return {"connector":str(connector).upper(),"capability_state":"READY" if ready else "BLOCKED","can_publish":bool(can_publish),"can_readback":bool(can_readback),"can_delete":bool(can_delete),"can_update":bool(can_update),"read_only_verification_supported":bool(can_readback)}
