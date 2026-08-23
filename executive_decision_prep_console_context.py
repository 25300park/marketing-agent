def build_decision_context_view(*,context_id,summary,scope):
    return {"context_id":str(context_id),"summary":str(summary),"scope":sorted(set(str(x) for x in (scope or []))),"read_only":True}
