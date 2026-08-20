from pathlib import Path
from cross_channel_intelligence_store import CrossChannelIntelligenceStore
from cross_channel_intelligence_service import CrossChannelIntelligenceService


def register_phase7_5_routes(app, request, json_utf8_response, memory_store):
    db=Path(__file__).with_name('cross_channel_intelligence.db')
    store=CrossChannelIntelligenceStore(db); svc=CrossChannelIntelligenceService(store)
    def respond(payload,status=200):
        try: return json_utf8_response(payload,status)
        except TypeError: return json_utf8_response(payload)

    @app.route('/api/cross-channel-intelligence',methods=['GET'])
    def phase7_5_root(): return respond(svc.read_model())
    @app.route('/api/cross-channel-intelligence/signals',methods=['GET'])
    def phase7_5_signals(): return respond({'signals':store.signals()})
    @app.route('/api/cross-channel-intelligence/opportunities',methods=['GET'])
    def phase7_5_opportunities(): return respond({'opportunities':store.opportunities()})
    @app.route('/api/cross-channel-intelligence/providers',methods=['GET'])
    def phase7_5_providers(): return respond({'providers':sorted({x.get('provider') for x in store.signals() if x.get('provider')})})
    @app.route('/api/cross-channel-intelligence/providers/<provider>',methods=['GET'])
    def phase7_5_provider(provider): return respond({'signals':[x for x in store.signals() if x.get('provider')==provider.upper()]})
    @app.route('/api/cross-channel-intelligence/evaluate',methods=['POST'])
    def phase7_5_evaluate():
        data=request.get_json(silent=True) or {}; return respond(svc.evaluate(data.get('evidence') or [],data.get('objective') or 'QUALIFIED_LEADS'))
    @app.route('/api/cross-channel-intelligence/evidence',methods=['GET'])
    def phase7_5_evidence(): return respond({'evidence':store.evidence()})
    @app.route('/api/cross-channel-intelligence/history',methods=['GET'])
    def phase7_5_history(): return respond({'history':store.events()})
