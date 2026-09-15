def evaluate_dispatch_timeout(*,accepted,started,acceptance_deadline_exceeded=False,execution_start_deadline_exceeded=False):
    timed=(not accepted and acceptance_deadline_exceeded) or (accepted and not started and execution_start_deadline_exceeded)
    return {"timed_out":bool(timed)}
