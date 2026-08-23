WINDOW_VERSION = "EXECUTIVE_ADOPTION_WINDOW/v1"

def build_adoption_window(*, window_id, start_at, end_at, owner_role):
    if not window_id or not owner_role:
        raise ValueError("ADOPTION_WINDOW_REQUIRED_FIELDS")
    return {
        "window_id":str(window_id),
        "start_at":start_at,
        "end_at":end_at,
        "owner_role":str(owner_role),
        "window_state":"PLANNED",
        "execution_mode":"MANUAL_ONLY",
    }
