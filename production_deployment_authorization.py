def intake_deployment_authorization(*,release_authorized,deployment_authorization_present,authorized_by):
    ok=bool(release_authorized and deployment_authorization_present and authorized_by)
    return {"authorization_state":"AUTHORIZED" if ok else "BLOCKED","authorized_by":authorized_by if ok else None,"auto_deploy_allowed":False}
