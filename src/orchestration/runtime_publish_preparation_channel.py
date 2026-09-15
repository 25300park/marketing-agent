def recheck_publish_channel(*,publish_channel,approved_channel):
    channel=str(publish_channel or "").upper(); approved=str(approved_channel or "").upper()
    valid=bool(channel) and channel==approved
    return {"publish_channel":channel,"approved_channel":approved,"channel_integrity_valid":valid,"retargeting_allowed":False}
