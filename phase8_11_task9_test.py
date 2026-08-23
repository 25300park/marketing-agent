from executive_archive_audit import ArchiveAuditLedger
l=ArchiveAuditLedger();r={"audit_id":"a1","policy_id":"p1"};l.append(r);l.append(r);assert len(l.list())==1
print("EI_8119_AUDIT_GATE_PASS = True")