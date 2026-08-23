OWNER_VERSION = "EXECUTIVE_ADOPTION_OWNER/v1"

def assign_manual_owner(*, proposal_id, owner_role, backup_role=None):
    if not owner_role:
        raise ValueError("OWNER_ROLE_REQUIRED")
    return {
        "proposal_id":str(proposal_id),
        "owner_role":str(owner_role),
        "backup_role":None if backup_role is None else str(backup_role),
        "authority":"MANUAL_EXECUTION_ONLY",
    }
