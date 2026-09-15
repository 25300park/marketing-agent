from src.ops.executive_console_evidence_link import build_evidence_link
r=build_evidence_link(evidence_id="e1",label="source",source_type="PHASE8",source_ref="snap1",freshness="FRESH")
assert r["freshness"]=="FRESH"
print("P91_TASK_11_EVIDENCE = PASS")