def evaluate_build_identity(*,commit_id,artifact_commit_id,version,build_id):
    valid=bool(commit_id and artifact_commit_id and version and build_id and str(commit_id)==str(artifact_commit_id))
    return {"identity_state":"VALID" if valid else "BLOCKED","build_identity_mismatch":not valid}
