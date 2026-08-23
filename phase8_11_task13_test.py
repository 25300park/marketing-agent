from executive_policy_archive_packet import build_archive_packet
r=build_archive_packet(closure_record={},version_record={},lifecycle_state="RETIRED",knowledge_entries=[],retention_state="RETAIN",evidence_refs=["b","a","a"])
assert r["archive_authority"]=="HUMAN_ONLY" and r["mutation_mode"]=="NONE" and r["evidence_refs"]==["a","b"]
print("EI_81113_PACKET_GATE_PASS = True")