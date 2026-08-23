def verify_content_metadata_consistency(*,target_match,channel_match,payload_match,metadata_match):
    valid=all((target_match,channel_match,payload_match,metadata_match))
    return {"consistency_valid":bool(valid),"mismatch_findings":[] if valid else [k for k,v in {"target":target_match,"channel":channel_match,"payload":payload_match,"metadata":metadata_match}.items() if not v]}
