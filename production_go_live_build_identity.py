def evaluate_deployed_build_identity_lock(*,release_commit_id,artifact_commit_id,deployed_commit_id,release_build_id,deployed_build_id):
    ok=(str(release_commit_id)==str(artifact_commit_id)==str(deployed_commit_id) and str(release_build_id)==str(deployed_build_id) and bool(release_build_id))
    return {"identity_state":"LOCKED" if ok else "BLOCKED","identity_mismatch":not ok}
