from budget_resource_optimization_store import BudgetResourceOptimizationStore
from budget_resource_optimization_service import BudgetResourceOptimizationService


def register_phase7_8_routes(app, request, json_utf8_response, memory_store):
    store=BudgetResourceOptimizationStore(); svc=BudgetResourceOptimizationService(store)
    @app.get('/api/budget-resource-intelligence')
    def phase7_8_root(): return json_utf8_response({'ok':True,'version':svc.version,'items':store.efficiencies()})
    @app.get('/api/budget-resource-intelligence/opportunities')
    def phase7_8_opportunities(): return json_utf8_response({'ok':True,'items':store.opportunities()})
    @app.get('/api/budget-resource-intelligence/resources')
    def phase7_8_resources(): return json_utf8_response({'ok':True,'items':store.resources()})
    @app.get('/api/budget-resource-intelligence/providers')
    def phase7_8_providers(): return json_utf8_response({'ok':True,'items':store.efficiencies()})
    @app.get('/api/budget-resource-intelligence/campaigns')
    def phase7_8_campaigns(): return json_utf8_response({'ok':True,'items':store.efficiencies()})
    @app.get('/api/budget-resource-intelligence/providers/<provider>')
    def phase7_8_provider(provider): return json_utf8_response({'ok':True,'items':[x for x in store.efficiencies() if x.get('provider')==provider.upper()]})
    @app.get('/api/budget-resource-intelligence/campaigns/<campaign_id>')
    def phase7_8_campaign(campaign_id): return json_utf8_response({'ok':True,'items':[x for x in store.efficiencies() if x.get('campaign_id')==campaign_id]})
    @app.post('/api/budget-resource-intelligence/evaluate')
    def phase7_8_evaluate():
        payload=request.get_json(silent=True) or {}; rec=svc.evaluate(payload); candidate=svc.candidate_from(payload); svc.store_candidate(candidate); return json_utf8_response({'ok':True,'record':rec,'candidate':candidate})
    @app.post('/api/budget-resource-intelligence/simulate')
    def phase7_8_simulate():
        payload=request.get_json(silent=True) or {}; candidate=payload.get('candidate') or {}; return json_utf8_response({'ok':True,'simulation':svc.simulate(candidate,payload.get('hypothetical_change_pct',0))})
    @app.get('/api/budget-resource-intelligence/evidence')
    def phase7_8_evidence(): return json_utf8_response({'ok':True,'items':store.evidence()})
    @app.get('/api/budget-resource-intelligence/history')
    def phase7_8_history(): return json_utf8_response({'ok':True,'items':store.history()})
