def snapshot_dependencies(depends_on):
    return {"depends_on":sorted(set(depends_on or [])),"immutable_snapshot":True,"dispatch_performed":False}
