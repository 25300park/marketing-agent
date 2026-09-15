def bind_publish_evidence(*,output_evidence_refs,qa_evidence_refs,ceo_decision_evidence_refs,publisher_evidence_refs):
    groups={"output_evidence_refs":sorted(set(output_evidence_refs or [])),"qa_evidence_refs":sorted(set(qa_evidence_refs or [])),"ceo_decision_evidence_refs":sorted(set(ceo_decision_evidence_refs or [])),"publisher_evidence_refs":sorted(set(publisher_evidence_refs or []))}
    complete=all(bool(v) for v in groups.values())
    return {**groups,"evidence_complete":complete,"immutable":True}
