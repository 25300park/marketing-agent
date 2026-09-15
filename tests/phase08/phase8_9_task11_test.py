from src.ops.executive_adoption_audit import AdoptionAuditLedger
l=AdoptionAuditLedger();r={"audit_id":"a1","proposal_id":"p1"};l.append(r);l.append(r);assert len(l.list())==1
print("EI_8911_AUDIT_GATE_PASS = True")