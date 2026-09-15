from src.ops.executive_knowledge_evidence_sufficiency import evaluate_evidence_sufficiency
assert evaluate_evidence_sufficiency(evidence_count=2,lineage_status="VALID",confidence=.8)=="SUFFICIENT"
assert evaluate_evidence_sufficiency(evidence_count=0,lineage_status="VALID",confidence=.8)=="BLOCKED"
print("EI_8127_EVIDENCE_GATE_PASS = True")