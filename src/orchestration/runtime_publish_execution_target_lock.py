def recheck_execution_target_channel(*,authorized_target,execution_target,authorized_channel,execution_channel):
    return {"target_lock_valid":bool(authorized_target) and str(authorized_target).upper()==str(execution_target).upper(),"channel_lock_valid":bool(authorized_channel) and str(authorized_channel).upper()==str(execution_channel).upper(),"retargeting_allowed":False}
