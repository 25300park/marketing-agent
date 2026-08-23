GATE_POLICY={
"PREPARE_CONTENT":{"qa":"POST_EXECUTION","ceo":"POST_EXECUTION","publisher":"PRE_PUBLISH"},
"PREPARE_COPY":{"qa":"POST_EXECUTION","ceo":"POST_EXECUTION","publisher":"PRE_PUBLISH"},
"PREPARE_DESIGN":{"qa":"POST_EXECUTION","ceo":"POST_EXECUTION","publisher":"PRE_PUBLISH"},
"PREPARE_VIDEO_PLAN":{"qa":"POST_EXECUTION","ceo":"POST_EXECUTION","publisher":"PRE_PUBLISH"},
"PREPARE_PUBLISHER_PAYLOAD":{"qa":"PRE_DISPATCH","ceo":"PRE_DISPATCH","publisher":"PRE_PUBLISH"},
}
def _ready(required,state,timing):
    if not required: return True
    if timing!="PRE_DISPATCH": return True
    return str(state or "").upper() in ("PASS","APPROVED","READY")
def evaluate_gate_readiness(*,work_type,qa_required,qa_state,ceo_required,ceo_state,publisher_required,publisher_state):
    w=str(work_type or "").upper()
    policy=GATE_POLICY.get(w,{"qa":"POST_EXECUTION","ceo":"POST_EXECUTION","publisher":"PRE_PUBLISH"})
    qa_ok=_ready(qa_required,qa_state,policy["qa"])
    ceo_ok=_ready(ceo_required,ceo_state,policy["ceo"])
    pub_ok=_ready(publisher_required,publisher_state,policy["publisher"])
    return {"gates_ready":qa_ok and ceo_ok and pub_ok,"gate_timing":policy,"gate_approval_performed":False}
