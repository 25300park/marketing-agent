from copy import deepcopy
SENSITIVE={"api_key","access_token","refresh_token","password","authorization","cookie","secret","credential_value","credential_secret","credentials"}
def redact_secret_fields(payload):
    def walk(v):
        if isinstance(v,dict):
            return {k:("***REDACTED***" if str(k).lower() in SENSITIVE else walk(c)) for k,c in v.items()}
        if isinstance(v,list): return [walk(x) for x in v]
        return v
    return walk(deepcopy(payload))
