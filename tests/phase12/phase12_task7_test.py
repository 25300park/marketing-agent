from src.adapters.live_connector_youtube import build_youtube_connector_adapter
r=build_youtube_connector_adapter(channel_id="yt1",credential_ref="yt_cred",live_enabled=False)
assert r["connector_state"]=="READY" and r["live_enabled"] is False
print("PHASE12_TASK_07_YOUTUBE = PASS")