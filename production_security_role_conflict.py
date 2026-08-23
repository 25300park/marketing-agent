ROLE_AUTHORITIES={
"QA":{"QA_DECIDE"},
"CEO":{"CEO_APPROVE"},
"PUBLISHER":{"PUBLISH_GATE"},
"ADMIN":{"ADMIN_ACCESS","READ_AUDIT","READ_RUNTIME"},
"OPERATOR":{"READ_RUNTIME"},
"VIEWER":{"READ_RUNTIME"},
"SYSTEM_RUNTIME":{"RUNTIME_EXECUTE"},
}
def detect_cross_role_conflict(*,role,requested_authority):
    allowed=ROLE_AUTHORITIES.get(str(role).upper(),set())
    return {"conflict_detected":str(requested_authority) not in allowed,"cross_role_borrowing_allowed":False}
