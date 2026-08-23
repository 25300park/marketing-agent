_ALLOWED={("PENDING","ACCEPTED"),("PENDING","REJECTED"),("PENDING","FAILED"),("PENDING","TIMED_OUT"),("ACCEPTED","RUNNING"),("ACCEPTED","FAILED"),("ACCEPTED","TIMED_OUT"),("RUNNING","SUCCEEDED"),("RUNNING","FAILED"),("RUNNING","TIMED_OUT"),("PENDING","CANCELLED"),("ACCEPTED","CANCELLED")}
def transition_dispatch_state(current,next_state):
    c=str(current).upper(); n=str(next_state).upper()
    return {"current":c,"next":n,"allowed":(c,n) in _ALLOWED}
