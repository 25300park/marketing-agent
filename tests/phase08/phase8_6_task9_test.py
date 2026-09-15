from executive_accountability_ledger import AccountabilityLedger
l=AccountabilityLedger();r={"record_id":"r1","decision_id":"d1"};l.append(r);l.append(r);assert len(l.list())==1
print("EI_869_LEDGER_GATE_PASS = True")