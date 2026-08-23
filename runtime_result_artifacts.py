def bind_output_artifacts(refs):
    vals=sorted(set(refs or []))
    return {"output_artifact_refs":vals,"new_artifact_store_created":False,"immutable":True}
