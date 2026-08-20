from phase7_e2e_store import Phase7E2EStore
from phase7_e2e_service import Phase7E2EService


def register_phase7_11_routes(app,request,json_utf8_response,memory_store):
    store=Phase7E2EStore(); svc=Phase7E2EService(store)
    @app.get('/api/phase7-e2e')
    def p711_root(): return json_utf8_response({'ok':True,'version':svc.version,'items':store.runs()})
    @app.get('/api/phase7-e2e/latest')
    def p711_latest():
        items=store.runs(); return json_utf8_response({'ok':True,'run':items[-1] if items else None})
    @app.get('/api/phase7-e2e/history')
    def p711_history(): return json_utf8_response({'ok':True,'items':store.events()})
    @app.post('/api/phase7-e2e/run')
    def p711_run(): return json_utf8_response({'ok':True,'run':svc.run_all()})
    @app.post('/api/phase7-e2e/run/<scenario>')
    def p711_run_scenario(scenario): return json_utf8_response({'ok':True,'scenario':svc.scenario(scenario)})
    @app.get('/api/phase7-e2e/<run_id>')
    def p711_get(run_id): return json_utf8_response({'ok':True,'run':store.get(run_id)})
    @app.get('/api/phase7-e2e/<run_id>/evidence')
    def p711_evidence(run_id): return json_utf8_response({'ok':True,'report':svc.report(run_id)})
    @app.get('/api/phase7-e2e/<run_id>/lineage')
    def p711_lineage(run_id):
        run=store.get(run_id); return json_utf8_response({'ok':True,'lineage':svc.lineage_integrity(run or {})})
    @app.get('/api/phase7-e2e/<run_id>/regression')
    def p711_regression(run_id): return json_utf8_response({'ok':True,'regression':svc.regression_contract()})
