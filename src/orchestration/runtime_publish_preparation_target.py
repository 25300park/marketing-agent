def recheck_publish_target(*,publish_target,approved_target):
    target=str(publish_target or "").upper(); approved=str(approved_target or "").upper()
    valid=bool(target) and target==approved
    return {"publish_target":target,"approved_target":approved,"target_integrity_valid":valid,"retargeting_allowed":False}
