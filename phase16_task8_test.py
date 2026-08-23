from operations_console_publisher import build_publisher_queue_console
r=build_publisher_queue_console([{"item_id":"p1","state":"PUBLISH_READY"}],role="PUBLISHER")
assert r["console_state"]=="READY" and r["human_authorization_bypass"] is False
print("PHASE16_TASK_08_PUBLISHER = PASS")