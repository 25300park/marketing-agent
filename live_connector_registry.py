def build_connector_registry(connectors):
    items=sorted(set(str(x).upper() for x in (connectors or [])))
    return {"registry_ready":bool(items),"connectors":items,"immutable":True}
