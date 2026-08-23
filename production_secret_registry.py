from copy import deepcopy
def build_secret_reference_registry(entries):
    rows=[deepcopy(x) for x in (entries or [])]
    refs=[str(x.get("credential_ref")) for x in rows if x.get("credential_ref")]
    ready=bool(rows) and len(refs)==len(rows) and len(set(refs))==len(refs)
    safe=[]
    for r in rows:
        safe.append({k:v for k,v in r.items() if str(k).lower() not in {"secret","password","access_token","refresh_token","api_key","credential_value"}})
    return {"registry_ready":ready,"entries":safe,"secret_values_stored":False,"immutable":True}
