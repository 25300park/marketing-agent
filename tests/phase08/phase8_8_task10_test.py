from src.ops.executive_policy_change_audit import PolicyChangeAuditLedger
l=PolicyChangeAuditLedger();r={"audit_id":"a1","proposal_id":"p1"};l.append(r);l.append(r);assert len(l.list())==1
print("EI_8810_AUDIT_GATE_PASS = True")