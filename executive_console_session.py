def build_console_session(*,session_id,user_id,role,issued_at,expires_at):
    if not session_id or not user_id or not role: raise ValueError("CONSOLE_SESSION_REQUIRED")
    return {"session_id":str(session_id),"user_id":str(user_id),"role":str(role).upper(),"issued_at":issued_at,"expires_at":expires_at,"session_state":"ACTIVE","mode":"READ_ONLY"}
