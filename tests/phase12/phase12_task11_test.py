from src.adapters.live_connector_payload_mapping import map_publish_payload
r=map_publish_payload(connector="WORDPRESS",canonical_payload={"title":"A","body":"B","media_refs":[]})
assert r["mapping_state"]=="READY" and r["provider_payload"]["title"]=="A"
print("PHASE12_TASK_11_PAYLOAD_MAPPING = PASS")