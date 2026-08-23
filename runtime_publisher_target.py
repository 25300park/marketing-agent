def bind_publish_target(*,publish_target,publish_channel,approved_target,approved_channel):
    target=str(publish_target or "").upper(); channel=str(publish_channel or "").upper()
    valid=target==str(approved_target or "").upper() and channel==str(approved_channel or "").upper() and bool(target) and bool(channel)
    return {"publish_target":target,"publish_channel":channel,"binding_state":"VALID" if valid else "BLOCKED","retargeting_allowed":False}
