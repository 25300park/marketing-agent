def bind_publish_artifacts(*,content_artifact_refs,media_artifact_refs,preview_artifact_refs):
    return {"content_artifact_refs":sorted(set(content_artifact_refs or [])),"media_artifact_refs":sorted(set(media_artifact_refs or [])),"preview_artifact_refs":sorted(set(preview_artifact_refs or [])),"new_artifact_generated":False,"new_artifact_store_created":False,"immutable":True}
