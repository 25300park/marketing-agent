from copy import deepcopy
def map_publish_payload(*,connector,canonical_payload):
    c=str(connector).upper(); p=deepcopy(canonical_payload or {})
    mapped={}
    if c=="WORDPRESS":
        mapped={"title":p.get("title"),"content":p.get("body"),"media_refs":p.get("media_refs",[])}
    elif c in ("META","INSTAGRAM"):
        mapped={"message":p.get("body"),"title":p.get("title"),"media_refs":p.get("media_refs",[])}
    elif c=="YOUTUBE":
        mapped={"title":p.get("title"),"description":p.get("body"),"media_refs":p.get("media_refs",[])}
    elif c=="TIKTOK":
        mapped={"caption":p.get("body"),"title":p.get("title"),"media_refs":p.get("media_refs",[])}
    ready=bool(c and p)
    if c=="WORDPRESS" and "title" in mapped:
        provider_payload={"title":mapped["title"],"body":mapped["content"],"media_refs":mapped["media_refs"]}
    else:
        provider_payload=mapped
    return {"connector":c,"mapping_state":"READY" if ready else "BLOCKED","provider_payload":provider_payload}
