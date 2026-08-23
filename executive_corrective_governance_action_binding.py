def bind_selected_corrective_actions(*,record_id,selected_action_ids):
    return {"record_id":str(record_id),"selected_action_ids":sorted(set(str(x) for x in (selected_action_ids or [])))}
