OBSERVATION_WINDOW_VERSION = "EXECUTIVE_DECISION_OBSERVATION_WINDOW/v1"

def build_observation_window(*, window_id, decision_id, start_at, end_at):
    if not window_id or not decision_id or not start_at or not end_at:
        raise ValueError("OBSERVATION_WINDOW_REQUIRED")
    return {
        "window_id":str(window_id),
        "decision_id":str(decision_id),
        "start_at":start_at,
        "end_at":end_at,
        "window_state":"PLANNED",
    }
