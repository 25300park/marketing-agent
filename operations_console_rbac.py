ROLE_SECTIONS={
"CEO":{"EXECUTIVE","CEO"},
"QA":{"QA","AUDIT"},
"PUBLISHER":{"PUBLISHER","CONNECTORS","AUDIT"},
"OPERATOR":{"RUNTIME","INCIDENTS","HEALTH","CONNECTORS","AGENTS","CAMPAIGNS"},
"ADMIN":{"SECURITY","AUDIT","HEALTH","RUNTIME"},
"VIEWER":{"EXECUTIVE","AGENTS","CAMPAIGNS","HEALTH"},
}
def evaluate_console_visibility(*,role,section,permission):
    allowed=str(section).upper() in ROLE_SECTIONS.get(str(role).upper(),set()) and bool(permission)
    return {"visibility_state":"AUTHORIZED" if allowed else "DENIED"}
