def resolve_existing_ceo_approval_structure(*,service_ref,existing_structure):
    valid=bool(service_ref) and bool(existing_structure)
    return {"service_ref":service_ref,"resolved":valid,"new_approval_system_created":False}
