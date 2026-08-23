def build_strategic_question_view(*,scenario_id,question,context_ref):
    return {"scenario_id":str(scenario_id),"question":str(question),"context_ref":str(context_ref),"read_only":True}
