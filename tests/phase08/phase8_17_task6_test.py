from executive_root_cause_classification import classify_root_causes
r=classify_root_causes([{"cause":"DATA_GAP"},{"cause":"DATA_GAP"},{"cause":"EXECUTION_VARIANCE"}])
assert r[0]["cause"]=="DATA_GAP" and r[0]["count"]==2
print("EI_8176_ROOT_CAUSE_GATE_PASS = True")