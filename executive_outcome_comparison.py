COMPARISON_VERSION = "EXECUTIVE_OUTCOME_COMPARISON/v1"

def compare_outcome(*, baseline, target, actual, direction):
    if actual is None or target is None:
        return {"outcome_state":"UNKNOWN","variance":None}
    variance = actual - target
    direction = str(direction or "UNKNOWN").upper()
    if direction == "UP":
        state = "ON_TRACK" if actual >= target else "OFF_TRACK"
    elif direction == "DOWN":
        state = "ON_TRACK" if actual <= target else "OFF_TRACK"
    elif direction == "FLAT":
        state = "ON_TRACK" if actual == target else "WATCH"
    else:
        state = "UNKNOWN"
    return {"outcome_state":state,"variance":variance,"baseline":baseline,"target":target,"actual":actual}
