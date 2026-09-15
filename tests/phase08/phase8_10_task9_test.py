from src.ops.executive_policy_outcome_audit import PolicyOutcomeAuditLedger
l=PolicyOutcomeAuditLedger();r={"audit_id":"a1","proposal_id":"p1"};l.append(r);l.append(r);assert len(l.list())==1
print("EI_8109_AUDIT_GATE_PASS = True")