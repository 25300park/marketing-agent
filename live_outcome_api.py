from pathlib import Path

def register_phase7_1_routes(app, request, json_utf8_response, memory_store):
    from live_outcome_store import LiveOutcomeStore
    from live_outcome_service import LiveOutcomeService
    db=Path(__file__).with_name('live_outcomes.db')
    service=LiveOutcomeService(LiveOutcomeStore(db))
    def body(): return request.get_json(silent=True) or {}
    app.add_url_rule('/api/live-outcomes','p71_outcomes',lambda:json_utf8_response(service.read_model()),methods=['GET'])
    app.add_url_rule('/api/live-outcomes/collect','p71_collect',lambda:json_utf8_response(service.collect(body())),methods=['POST'])
    app.add_url_rule('/api/live-outcomes/providers/<provider>/collect','p71_provider_collect',lambda provider:json_utf8_response(service.collect(dict(body(),provider=provider))),methods=['POST'])
    app.add_url_rule('/api/live-outcomes/snapshots','p71_snapshots',lambda:json_utf8_response({'snapshots':service.store.snapshots()}),methods=['GET'])
    app.add_url_rule('/api/live-outcomes/providers','p71_providers',lambda:json_utf8_response(service.read_model()['providers']),methods=['GET'])
