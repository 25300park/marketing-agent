def build_decision_question_view(*,decision_id,question,source_ref):
    return {"decision_id":str(decision_id),"question":str(question),"source_ref":str(source_ref),"read_only":True}
