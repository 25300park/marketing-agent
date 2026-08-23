class ProductionCredentialResolver:
    def __init__(self, metadata_by_ref, value_loader):
        self._metadata={str(k):dict(v) for k,v in (metadata_by_ref or {}).items()}
        self._value_loader=value_loader
    def resolve(self,*,credential_ref,environment,scope):
        meta=self._metadata.get(str(credential_ref))
        if not meta:
            return {"resolution_state":"BLOCKED","reason":"CREDENTIAL_MISSING","persisted":False}
        if str(meta.get("environment")).lower()!=str(environment).lower():
            return {"resolution_state":"BLOCKED","reason":"CREDENTIAL_ENVIRONMENT_MISMATCH","persisted":False}
        if str(meta.get("scope")).upper()!=str(scope).upper():
            return {"resolution_state":"BLOCKED","reason":"CREDENTIAL_SCOPE_MISMATCH","persisted":False}
        if not meta.get("available"):
            return {"resolution_state":"BLOCKED","reason":"CREDENTIAL_UNAVAILABLE","persisted":False}
        value=self._value_loader(str(credential_ref))
        if value in (None,""):
            return {"resolution_state":"BLOCKED","reason":"CREDENTIAL_VALUE_MISSING","persisted":False}
        return {"resolution_state":"READY","secret_value":value,"persisted":False,"credential_ref":credential_ref}
