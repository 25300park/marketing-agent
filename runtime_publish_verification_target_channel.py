def verify_published_target_channel(*,executed_target,verified_target,executed_channel,verified_channel):
    return {"target_match":bool(executed_target) and str(executed_target).upper()==str(verified_target).upper(),"channel_match":bool(executed_channel) and str(executed_channel).upper()==str(verified_channel).upper(),"retargeting_allowed":False}
