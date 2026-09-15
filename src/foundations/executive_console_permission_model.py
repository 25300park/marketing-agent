from src.foundations.executive_console_role_model import ROLE_CAPABILITIES
def evaluate_console_permission(*,role,permission):
    allowed=str(permission).upper() in ROLE_CAPABILITIES.get(str(role).upper(),set())
    return {"allowed":allowed,"role":str(role).upper(),"permission":str(permission).upper(),"execution_authority":"NONE"}
