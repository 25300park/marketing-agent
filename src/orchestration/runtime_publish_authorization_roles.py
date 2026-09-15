from src.foundations.runtime_publish_authorization_contracts import HUMAN_ORIGINS
ROLE_MAP={"HUMAN_CEO":{"CEO"},"AUTHORIZED_HUMAN_PUBLISHER":{"PUBLISHER","PUBLISH_OPERATOR"},"AUTHORIZED_HUMAN_OPERATOR":{"PUBLISH_OPERATOR","OPERATIONS"}}
def validate_authorized_human_role(*,decision_origin,approver_role):
    origin=str(decision_origin or "").upper(); role=str(approver_role or "").upper()
    return {"authorized_human_role":origin in HUMAN_ORIGINS and role in ROLE_MAP.get(origin,set())}
