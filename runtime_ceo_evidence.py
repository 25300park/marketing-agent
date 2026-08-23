def bind_ceo_evidence(*,input_evidence_refs,output_evidence_refs,decision_evidence_refs):
    return {"input_evidence_refs":sorted(set(input_evidence_refs or [])),"output_evidence_refs":sorted(set(output_evidence_refs or [])),"decision_evidence_refs":sorted(set(decision_evidence_refs or [])),"immutable":True}
