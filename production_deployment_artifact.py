def verify_deployment_artifact_integrity(*,release_commit_id,artifact_commit_id,release_version,artifact_version,release_build_id,artifact_build_id,artifact_hash_present):
    ok=(bool(artifact_hash_present) and str(release_commit_id)==str(artifact_commit_id) and str(release_version)==str(artifact_version) and str(release_build_id)==str(artifact_build_id))
    return {"artifact_state":"VALID" if ok else "BLOCKED","identity_mismatch":not ok}
