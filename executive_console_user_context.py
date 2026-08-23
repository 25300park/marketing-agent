def build_console_user_context(*,user_id,display_label,role,scope):
    return {"user_id":str(user_id),"display_label":str(display_label),"role":str(role).upper(),"scope":sorted(set(str(x) for x in (scope or [])))}
