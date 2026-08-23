def resolve_qa_requirement(*,qa_required):
    return {"qa_required":bool(qa_required),"qa_state":"PENDING" if qa_required else "NOT_REQUIRED","override_allowed":False}
