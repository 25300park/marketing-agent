from optimization_proposal_store import OptimizationProposalStore
from optimization_proposal_service import OptimizationProposalService


def register_phase7_9_routes(app, request, json_utf8_response, memory_store):
    store=OptimizationProposalStore(); svc=OptimizationProposalService(store)
    @app.get('/api/optimization-proposals')
    def p79_list(): return json_utf8_response({'ok':True,'version':svc.version,'items':store.proposals()})
    @app.get('/api/optimization-proposals/<proposal_id>')
    def p79_get(proposal_id): return json_utf8_response({'ok':True,'proposal':store.get(proposal_id)})
    @app.post('/api/optimization-proposals')
    def p79_create():
        payload=request.get_json(silent=True) or {}; return json_utf8_response({'ok':True,'proposal':svc.from_candidate(payload,created_by=payload.get('created_by','HUMAN_OPERATOR'))})
    @app.post('/api/optimization-proposals/from-candidate')
    def p79_from_candidate():
        payload=request.get_json(silent=True) or {}; return json_utf8_response({'ok':True,'proposal':svc.from_candidate(payload,created_by=payload.get('created_by','AI'))})
    @app.post('/api/optimization-proposals/<proposal_id>/request-review')
    def p79_review(proposal_id): return json_utf8_response({'ok':True,'proposal':svc.request_review(proposal_id)})
    @app.post('/api/optimization-proposals/<proposal_id>/request-approval')
    def p79_request_approval(proposal_id): return json_utf8_response({'ok':True,'proposal':svc.request_approval(proposal_id)})
    @app.post('/api/optimization-proposals/<proposal_id>/approve')
    def p79_approve(proposal_id):
        payload=request.get_json(silent=True) or {}; return json_utf8_response({'ok':True,'proposal':svc.approve(proposal_id,payload.get('approver',''),payload.get('approval_expires_at'))})
    @app.post('/api/optimization-proposals/<proposal_id>/reject')
    def p79_reject(proposal_id):
        payload=request.get_json(silent=True) or {}; return json_utf8_response({'ok':True,'proposal':svc.reject(proposal_id,payload.get('reviewer','CEO_APPROVER'))})
    @app.post('/api/optimization-proposals/<proposal_id>/revoke')
    def p79_revoke(proposal_id):
        payload=request.get_json(silent=True) or {}; return json_utf8_response({'ok':True,'proposal':svc.revoke(proposal_id,payload.get('reviewer','CEO_APPROVER'))})
    @app.post('/api/optimization-proposals/<proposal_id>/revalidate')
    def p79_revalidate(proposal_id):
        payload=request.get_json(silent=True) or {}; return json_utf8_response({'ok':True,'result':svc.revalidate(proposal_id,payload)})
    @app.post('/api/optimization-proposals/<proposal_id>/prepare-handoff')
    def p79_prepare_handoff(proposal_id): return json_utf8_response({'ok':True,'handoff':svc.prepare_handoff(proposal_id)})
    @app.get('/api/optimization-proposals/<proposal_id>/evidence')
    def p79_evidence(proposal_id): return json_utf8_response({'ok':True,'items':[x for x in store.evidence() if True]})
    @app.get('/api/optimization-proposals/<proposal_id>/history')
    def p79_history(proposal_id): return json_utf8_response({'ok':True,'items':store.history()})
    @app.get('/api/optimization-proposals/<proposal_id>/handoff')
    def p79_handoff(proposal_id): return json_utf8_response({'ok':True,'items':[x for x in store.handoffs() if x.get('proposal_id')==proposal_id]})
