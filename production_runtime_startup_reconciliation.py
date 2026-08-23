def reconcile_startup_state(**counts):
    blockers={k:int(v or 0) for k,v in counts.items() if int(v or 0)>0}
    return {"reconciliation_state":"CONSISTENT" if not blockers else "ATTENTION_REQUIRED","blocking_counts":blockers,"mutation_performed":False}
