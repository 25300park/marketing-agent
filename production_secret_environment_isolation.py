def verify_secret_environment_isolation(*,credential_environment,runtime_environment,credential_classification):
    ce=str(credential_environment).lower(); re=str(runtime_environment).lower(); cc=str(credential_classification).upper()
    valid=ce==re and not (cc=="DEVELOPMENT" and re=="production") and not (cc=="PRODUCTION" and re in ("test","development"))
    return {"isolation_state":"VALID" if valid else "BLOCKED","cross_environment_use_allowed":False}
