def recheck_publish_scope_lock(*,publish_target,prepared_target,publish_channel,prepared_channel):
    return {"target_lock_valid":str(publish_target).upper()==str(prepared_target).upper() and bool(publish_target),"channel_lock_valid":str(publish_channel).upper()==str(prepared_channel).upper() and bool(publish_channel),"retargeting_allowed":False}
