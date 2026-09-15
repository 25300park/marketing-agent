def evaluate_api_authorization(*,identity,role,permission,environment,resource_scope,allowed_scope,lifecycle_allows,rbac_authorized):
    valid=all((identity,role,permission,environment,resource_scope,allowed_scope)) and str(resource_scope)==str(allowed_scope) and lifecycle_allows and rbac_authorized
    return {"authorization_state":"AUTHORIZED" if valid else "DENIED","identity":identity,"role":str(role).upper(),"permission":permission}
