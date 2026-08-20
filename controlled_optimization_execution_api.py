from controlled_optimization_execution_store import ControlledOptimizationExecutionStore
from controlled_optimization_execution_service import ControlledOptimizationExecutionService


def register_phase7_10_routes(app,request,json_utf8_response,memory_store):
    store=ControlledOptimizationExecutionStore(); svc=ControlledOptimizationExecutionService(store)
    @app.get('/api/optimization-executions')
    def p710_list(): return json_utf8_response({'ok':True,'version':svc.version,'items':store.executions()})
    @app.get('/api/optimization-executions/<execution_id>')
    def p710_get(execution_id): return json_utf8_response({'ok':True,'execution':store.get(execution_id)})
    @app.post('/api/optimization-executions/from-handoff')
    def p710_from_handoff():
        payload=request.get_json(silent=True) or {}; return json_utf8_response({'ok':True,'execution':svc.from_handoff(payload,payload.get('requested_by','HUMAN_OPERATOR'))})
    @app.post('/api/optimization-executions/<execution_id>/validate')
    def p710_validate(execution_id): return json_utf8_response({'ok':True,'result':svc.validate(execution_id,request.get_json(silent=True) or {})})
    @app.post('/api/optimization-executions/<execution_id>/prepare')
    def p710_prepare(execution_id): return json_utf8_response({'ok':True,'execution':svc.prepare(execution_id,request.get_json(silent=True) or {})})
    @app.post('/api/optimization-executions/<execution_id>/execute')
    def p710_execute(execution_id):
        payload=request.get_json(silent=True) or {}; return json_utf8_response({'ok':True,'attempt':svc.execute(execution_id,payload,payload.get('actor',''))})
    @app.post('/api/optimization-executions/<execution_id>/verify')
    def p710_verify(execution_id): return json_utf8_response({'ok':True,'verification':svc.verify(execution_id,request.get_json(silent=True) or {})})
    @app.post('/api/optimization-executions/<execution_id>/reconcile')
    def p710_reconcile(execution_id): return json_utf8_response({'ok':True,'execution':svc.reconcile(execution_id,request.get_json(silent=True) or {})})
    @app.post('/api/optimization-executions/<execution_id>/request-rollback')
    def p710_request_rollback(execution_id):
        payload=request.get_json(silent=True) or {}; return json_utf8_response({'ok':True,'rollback':svc.request_rollback(execution_id,payload.get('authorization_ref'))})
    @app.post('/api/optimization-executions/<execution_id>/rollback')
    def p710_rollback(execution_id):
        payload=request.get_json(silent=True) or {}; return json_utf8_response({'ok':True,'rollback':svc.rollback(execution_id,payload.get('authorization_ref'))})
    @app.post('/api/optimization-executions/<execution_id>/verify-rollback')
    def p710_verify_rollback(execution_id): return json_utf8_response({'ok':True,'result':svc.verify_rollback(execution_id,request.get_json(silent=True) or {})})
    @app.post('/api/optimization-executions/<execution_id>/cancel')
    def p710_cancel(execution_id): return json_utf8_response({'ok':True,'execution':svc.cancel(execution_id)})
    @app.get('/api/optimization-executions/<execution_id>/receipt')
    def p710_receipt(execution_id): return json_utf8_response({'ok':True,'receipt':store.latest_receipt(execution_id)})
    @app.get('/api/optimization-executions/<execution_id>/history')
    def p710_history(execution_id): return json_utf8_response({'ok':True,'items':store.history()})
    @app.get('/api/optimization-executions/<execution_id>/measurement-handoff')
    def p710_measurement(execution_id): return json_utf8_response({'ok':True,'handoff':store.measurement_handoff(execution_id)})
