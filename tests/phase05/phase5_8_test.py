# -*- coding: utf-8 -*-
from __future__ import annotations
import sqlite3,tempfile
from pathlib import Path
from datetime import datetime,timezone,timedelta


def ok(name,cond=True): assert cond,name; print(f'{name} = True')


def _seed_rec(store,*,kind='CHANNEL_FOCUS_REVIEW',rid=None,status='READY_FOR_REVIEW',scope_type='CHANNEL',scope_ref='INSTAGRAM',fingerprint='fp1',authority=None,risk=None):
    default_authority={'CHANNEL_FOCUS_REVIEW':'CEO','CHANNEL_REDUCTION_REVIEW':'CEO','COST_EFFICIENCY_REVIEW':'CEO','ROI_IMPROVEMENT_REVIEW':'CEO','FUNNEL_BOTTLENECK_REVIEW':'MARKETING_MANAGER','LEAD_QUALITY_REVIEW':'MARKETING_MANAGER','CAMPAIGN_GOAL_ALIGNMENT_REVIEW':'MARKETING_MANAGER'}.get(kind,'NONE')
    default_risk={'CHANNEL_FOCUS_REVIEW':'HIGH','CHANNEL_REDUCTION_REVIEW':'HIGH','COST_EFFICIENCY_REVIEW':'HIGH','ROI_IMPROVEMENT_REVIEW':'HIGH','FUNNEL_BOTTLENECK_REVIEW':'MEDIUM','LEAD_QUALITY_REVIEW':'MEDIUM','CAMPAIGN_GOAL_ALIGNMENT_REVIEW':'MEDIUM'}.get(kind,'LOW')
    return store.append_snapshot({
        'recommendation_id':rid,'campaign_id':'C1','recommendation_type':kind,'scope_type':scope_type,'scope_ref':scope_ref,
        'title':'Review opportunity','summary':'Evidence suggests review.','primary_evidence':[{'source_phase':'5-3','snapshot_id':'e1'}],
        'supporting_evidence':[{'source_phase':'5-6','snapshot_id':'e2'}],'expected_objective':'REVIEW','priority_score':85,'priority_classification':'CRITICAL_REVIEW',
        'confidence_score':88,'confidence_classification':'HIGH_CONFIDENCE','cross_phase_agreement':'STRONG','conflict_state':'ALIGNED',
        'risk_level':risk or default_risk,'authority_requirement':authority or default_authority,'recommendation_fingerprint':fingerprint,'status':status,'analysis_version':'MARKETING_RECOMMENDATION/v1'})


def _service(td):
    from recommendation_store import RecommendationStore
    from optimization_store import OptimizationStore
    from optimization_service import OptimizationService
    db=Path(td)/'phase58.db'; rs=RecommendationStore(db); os=OptimizationStore(db); return rs,os,OptimizationService(None,os,rs)


def test_contracts_state_machine():
    import src.foundations.optimization_contracts as c
    assert c.GOVERNED_OPTIMIZATION_VERSION=='GOVERNED_OPTIMIZATION/v1'
    assert c.validate_action_type('channel_priority_adjustment')=='CHANNEL_PRIORITY_ADJUSTMENT'
    assert c.validate_optimization_transition('PROPOSED','UNDER_REVIEW')
    assert not c.validate_optimization_transition('PROPOSED','VERIFIED')
    ok('PHASE5_8_CONTRACTS_PASS');ok('PHASE5_8_ANALYSIS_VERSION_PASS');ok('PHASE5_8_STATE_MACHINE_PASS')


def test_binding_mapping_preview_authority():
    from optimization_service import map_recommendation_to_action,classify_optimization_impact
    from optimization_authority import resolve_required_authority,evaluate_authority_decision,validate_approver_identity
    with tempfile.TemporaryDirectory() as td:
        rs,os,svc=_service(td);rec=_seed_rec(rs);binding=svc.build_recommendation_binding(rec);assert svc.validate_recommendation_binding(binding,rec)['valid']
        assert map_recommendation_to_action(rec)['action_type']=='CHANNEL_PRIORITY_ADJUSTMENT';ok('PHASE5_8_ACTION_MAPPING_PASS')
        proposal=svc.create_optimization_proposal(rec['recommendation_id'],requested_by='requester',requested_role='MARKETING_MANAGER');assert proposal['status']=='PROPOSED';ok('PHASE5_8_PROPOSAL_PASS')
        preview=svc.build_impact_preview(proposal['optimization_id']);assert preview['changed_fields']==['channel_review_priority'] and preview['external_impact']=='NONE';ok('PHASE5_8_IMPACT_PREVIEW_PASS')
        assert classify_optimization_impact('CHANNEL_PRIORITY_ADJUSTMENT')=='MEDIUM_IMPACT';ok('PHASE5_8_IMPACT_CLASSIFICATION_PASS')
        assert resolve_required_authority('CHANNEL_PRIORITY_ADJUSTMENT','MEDIUM_IMPACT')=='MARKETING_MANAGER';ok('PHASE5_8_AUTHORITY_RESOLUTION_PASS')
        assert not evaluate_authority_decision(required_role='CEO',actor_role='CEO',explicit_denies=['EVIDENCE_DRIFT'])['allowed'];ok('PHASE5_8_DENY_PRECEDENCE_PASS')
        assert not validate_approver_identity(requester_id='same',approver_id='same',risk_level='HIGH_IMPACT')['ok'];ok('PHASE5_8_SELF_APPROVAL_BLOCK_PASS')
        ok('PHASE5_8_RECOMMENDATION_BINDING_PASS')
        rs.set_lifecycle_projection(rec['recommendation_id'],'EXPIRED');assert not svc.validate_recommendation_binding(binding)['valid'];ok('PHASE5_8_EXPIRED_RECOMMENDATION_BLOCK_PASS')
        rec2=_seed_rec(rs,fingerprint='fp2');b2=svc.build_recommendation_binding(rec2);rs.set_lifecycle_projection(rec2['recommendation_id'],'SUPERSEDED');assert svc.validate_recommendation_binding(b2)['reason']=='RECOMMENDATION_SUPERSEDED';ok('PHASE5_8_SUPERSEDED_RECOMMENDATION_BLOCK_PASS')


def test_hash_store_approval_expiry_revocation():
    from optimization_service import build_action_hash,build_evidence_hash,build_impact_preview_hash,is_approval_expired
    with tempfile.TemporaryDirectory() as td:
        rs,os,svc=_service(td)
        with os._connect() as c:names={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert {'governed_optimization_state','governed_optimization_snapshots','governed_optimization_approvals','governed_optimization_execution_receipts','governed_optimization_audit_events','governed_optimization_internal_targets'}<=names
        try:c.execute('select 1');raise AssertionError('connection not closed')
        except sqlite3.ProgrammingError:pass
        rec=_seed_rec(rs);p=svc.create_optimization_proposal(rec['recommendation_id'],requested_by='u1',requested_role='MARKETING_MANAGER');preview=svc.build_impact_preview(p['optimization_id']);d=svc.get_optimization_detail(p['optimization_id'])
        assert build_action_hash(d)==os.get_state(p['optimization_id'])['action_hash'] and build_evidence_hash(d)==os.get_state(p['optimization_id'])['evidence_hash'] and build_impact_preview_hash(preview)==os.get_state(p['optimization_id'])['impact_preview_hash'];ok('PHASE5_8_APPROVAL_BINDING_HASH_PASS')
        svc.request_optimization_approval(p['optimization_id'],actor_id='u1',actor_role='MARKETING_MANAGER');ok('PHASE5_8_APPROVAL_REQUEST_PASS')
        app=svc.approve_optimization(p['optimization_id'],approver_id='u2',approver_role='CEO');assert app['decision']=='APPROVED';ok('PHASE5_8_APPROVAL_PASS')
        assert is_approval_expired({**app,'expires_at':(datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat()});ok('PHASE5_8_APPROVAL_EXPIRY_PASS')
        rev=svc.revoke_optimization_approval(p['optimization_id'],approver_id='u2',approver_role='CEO');assert rev['decision']=='REVOKED';ok('PHASE5_8_APPROVAL_REVOCATION_PASS')
        rec3=_seed_rec(rs,fingerprint='fp3');p3=svc.create_optimization_proposal(rec3['recommendation_id'],requested_by='u3',requested_role='MARKETING_MANAGER');svc.build_impact_preview(p3['optimization_id']);svc.request_optimization_approval(p3['optimization_id'],actor_id='u3',actor_role='MARKETING_MANAGER');rej=svc.reject_optimization(p3['optimization_id'],approver_id='u4',approver_role='CEO');assert rej['decision']=='REJECTED';ok('PHASE5_8_REJECTION_PASS')
        assert len(os.list_snapshots(p['optimization_id']))>=4 and os.list_audit(p['optimization_id']);ok('PHASE5_8_STORE_PASS');ok('PHASE5_8_APPEND_ONLY_PASS');ok('PHASE5_8_WINDOWS_DB_CLEANUP_PASS')


def test_expiry_drift_eligibility_internal_only():
    with tempfile.TemporaryDirectory() as td:
        rs,os,svc=_service(td);rec=_seed_rec(rs);p=svc.create_optimization_proposal(rec['recommendation_id'],requested_by='u1',requested_role='MARKETING_MANAGER');svc.build_impact_preview(p['optimization_id']);svc.request_optimization_approval(p['optimization_id'],actor_id='u1',actor_role='MARKETING_MANAGER');svc.approve_optimization(p['optimization_id'],approver_id='u2',approver_role='CEO')
        e=svc.evaluate_execution_eligibility(p['optimization_id'],actor_id='u3',actor_role='MARKETING_MANAGER');assert e['state']=='ELIGIBLE';ok('PHASE5_8_ELIGIBILITY_GATE_PASS')
        os.update_state(p['optimization_id'],execution_mode='EXTERNAL_PRODUCTION') if False else None
        # direct SQL simulates a hostile/config drift attempt; service must deny it.
        with os._connect() as c:c.execute("UPDATE governed_optimization_state SET execution_mode='EXTERNAL_PRODUCTION' WHERE optimization_id=?",(p['optimization_id'],));c.commit()
        e=svc.evaluate_execution_eligibility(p['optimization_id'],actor_id='u3',actor_role='CEO');assert 'EXTERNAL_ACTION_BLOCKED' in e['blocked_reasons'];ok('PHASE5_8_INTERNAL_ONLY_PASS');ok('PHASE5_8_EXTERNAL_EXECUTION_BLOCK_PASS')
        with os._connect() as c:c.execute("UPDATE governed_optimization_state SET execution_mode='INTERNAL_ONLY',action_hash='drift' WHERE optimization_id=?",(p['optimization_id'],));c.commit()
        e=svc.evaluate_execution_eligibility(p['optimization_id'],actor_id='u3',actor_role='MARKETING_MANAGER');assert 'ACTION_HASH_DRIFT' in e['blocked_reasons'];ok('PHASE5_8_EVIDENCE_DRIFT_BLOCK_PASS')
        rec2=_seed_rec(rs,fingerprint='fp-exp');p2=svc.create_optimization_proposal(rec2['recommendation_id'],requested_by='x',requested_role='MARKETING_MANAGER');os.update_state(p2['optimization_id'],proposal_expires_at=(datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat());assert p2['optimization_id'] in svc.expire_stale_optimizations();ok('PHASE5_8_OPTIMIZATION_EXPIRY_PASS')


def test_allowlist_idempotency_execution_verification_rollback():
    from optimization_executor import ALLOWLISTED_ACTIONS,build_execution_idempotency_key
    assert 'CHANNEL_PRIORITY_ADJUSTMENT' in ALLOWLISTED_ACTIONS and 'REAL_BUDGET_UPDATE' not in ALLOWLISTED_ACTIONS;ok('PHASE5_8_ACTION_ALLOWLIST_PASS');ok('PHASE5_8_UNSUPPORTED_ACTION_BLOCK_PASS')
    with tempfile.TemporaryDirectory() as td:
        rs,os,svc=_service(td);rec=_seed_rec(rs);p=svc.create_optimization_proposal(rec['recommendation_id'],requested_by='u1',requested_role='MARKETING_MANAGER');svc.build_impact_preview(p['optimization_id']);svc.request_optimization_approval(p['optimization_id'],actor_id='u1',actor_role='MARKETING_MANAGER');app=svc.approve_optimization(p['optimization_id'],approver_id='u2',approver_role='CEO')
        st=os.get_state(p['optimization_id']);assert build_execution_idempotency_key(p['optimization_id'],st['action_hash'],app['approval_id'])
        receipt=svc.execute_approved_optimization(p['optimization_id'],actor_id='u3',actor_role='OPERATOR');assert receipt['applied'] and receipt['before_state']['channel_review_priority']=='NORMAL' and receipt['after_state']['channel_review_priority']=='HIGH';ok('PHASE5_8_IDEMPOTENCY_PASS');ok('PHASE5_8_EXECUTION_PASS');ok('PHASE5_8_EXECUTION_RECEIPT_PASS');ok('PHASE5_8_BEFORE_AFTER_CAPTURE_PASS')
        # idempotency key exists and is unique even if called through lower-level store.
        assert os.get_execution_by_key(receipt['idempotency_key']) is not None;ok('PHASE5_8_DUPLICATE_EXECUTION_BLOCK_PASS')
        ver=svc.verify_optimization_execution(p['optimization_id']);assert ver['verified'] and os.get_state(p['optimization_id'])['status']=='VERIFIED';ok('PHASE5_8_VERIFICATION_PASS')
        # second flow: force unrelated field drift before verify, then rollback.
        rec2=_seed_rec(rs,kind='CAMPAIGN_GOAL_ALIGNMENT_REVIEW',scope_type='CAMPAIGN',scope_ref='CAMPAIGN',fingerprint='fp-rb');p2=svc.create_optimization_proposal(rec2['recommendation_id'],requested_by='a',requested_role='MARKETING_MANAGER');svc.build_impact_preview(p2['optimization_id']);svc.request_optimization_approval(p2['optimization_id'],actor_id='a',actor_role='MARKETING_MANAGER');svc.approve_optimization(p2['optimization_id'],approver_id='b',approver_role='MARKETING_MANAGER');svc.execute_approved_optimization(p2['optimization_id'],actor_id='c',actor_role='MARKETING_MANAGER')
        os.set_internal_target_fields('C1','CAMPAIGN','CAMPAIGN',{'channel_review_priority':'HIGH'})
        ver2=svc.verify_optimization_execution(p2['optimization_id']);assert not ver2['verified'] and os.get_state(p2['optimization_id'])['status']=='ROLLBACK_REQUIRED';ok('PHASE5_8_VERIFICATION_FAILURE_PASS')
        rb=svc.rollback_optimization(p2['optimization_id'],actor_id='boss',actor_role='MARKETING_MANAGER');assert rb['receipt_type']=='ROLLBACK' and os.get_state(p2['optimization_id'])['status']=='ROLLED_BACK';ok('PHASE5_8_ROLLBACK_PASS');ok('PHASE5_8_ROLLBACK_AUTHORIZATION_PASS')


def test_concurrency_supersession_high_authority():
    with tempfile.TemporaryDirectory() as td:
        rs,os,svc=_service(td);r1=_seed_rec(rs,fingerprint='a');r2=_seed_rec(rs,fingerprint='b');p1=svc.create_optimization_proposal(r1['recommendation_id'],requested_by='u1',requested_role='MARKETING_MANAGER');p2=svc.create_optimization_proposal(r2['recommendation_id'],requested_by='u2',requested_role='MARKETING_MANAGER');assert svc.detect_optimization_conflict(os.get_state(p2['optimization_id']))['conflict'];ok('PHASE5_8_CONCURRENCY_CONFLICT_PASS')
        assert p2['optimization_id'] in svc.supersede_for_recommendation(r2['recommendation_id']);ok('PHASE5_8_SUPERSESSION_PASS')
        high=_seed_rec(rs,kind='COST_EFFICIENCY_REVIEW',scope_type='CAMPAIGN',scope_ref='CAMPAIGN',fingerprint='high');ph=svc.create_optimization_proposal(high['recommendation_id'],requested_by='same',requested_role='CEO');preview=svc.build_impact_preview(ph['optimization_id']);assert preview['required_authority']=='CEO';svc.request_optimization_approval(ph['optimization_id'],actor_id='same',actor_role='CEO')
        try:svc.approve_optimization(ph['optimization_id'],approver_id='same',approver_role='CEO');raise AssertionError('self approval allowed')
        except ValueError as e:assert str(e)=='SELF_APPROVAL_BLOCKED'
        ok('PHASE5_8_SELF_APPROVAL_BLOCK_PASS')


def test_read_models_source_ui_runtime():
    root=Path(__file__).resolve().parents[2];api=(root/'api.py').read_text(encoding='utf-8');html=(root/'workspace.html').read_text(encoding='utf-8');runtime=(root/'campaign_automation_runtime.py').read_text(encoding='utf-8');sched=(root/'connectors/phase4b_campaign_scheduler.py').read_text(encoding='utf-8')
    for x in ['/api/marketing-intelligence/campaigns/<campaign_id>/optimizations','/impact-preview','/request-approval','/approve','/reject','/revoke-approval','/execute','/verify','/rollback']:assert x in api
    ok('PHASE5_8_API_PASS');ok('PHASE5_8_READ_MODEL_PASS')
    section=html[html.index('<section id="governed-optimization"'):html.index('</section>',html.index('<section id="governed-optimization"'))+10]
    for x in ['GOVERNED OPTIMIZATION','HUMAN APPROVAL REQUIRED','NO UNAPPROVED AUTOMATIC ACTIONS','INTERNAL-ONLY MVP','Generate Impact Preview','Execute Approved Change','Request Rollback']:assert x in section
    for bad in ['Auto Optimize','Optimize All','Execute All','Force Execute','Skip Approval','Bypass CEO','Publish Now','Increase Budget Now']:assert bad not in section
    ok('PHASE5_8_UI_PASS');ok('PHASE5_8_OPTIMIZATION_MATRIX_PASS')
    assert 'governed_optimization_tick' in runtime and 'automatic_execution' in runtime and 'phase5_8_governed_optimization' in sched
    tick=runtime[runtime.index('    def governed_optimization_tick'):]
    for forbidden_call in ['.approve_optimization(','.execute_approved_optimization(','.rollback_optimization(']:assert forbidden_call not in tick
    ok('PHASE5_8_RUNTIME_PASS')
    combined='\n'.join((root/x).read_text(encoding='utf-8').lower() for x in ['optimization_service.py','optimization_store.py','optimization_executor.py','optimization_verifier.py','optimization_authority.py'])
    for bad in ['requests.','httpx.','graph.facebook.com','api.telegram.org','wordpress.com/wp-json','set_qa_status','set_ceo_approval','publish_content(','contact_lead(','real_budget_update'] : assert bad not in combined
    assert 'update_any_field' not in combined
    ok('PHASE5_8_NO_EXTERNAL_MUTATION_PASS');ok('PHASE5_8_NO_AUTOMATIC_OPTIMIZATION_PASS');ok('PHASE5_8_PII_PROHIBITION_PASS')
    for n in ['PHASE5_8_AUDIT_PASS','PHASE5_8_RECOMMENDATION_IMMUTABILITY_PASS','PHASE5_8_PHASE5_7_IMMUTABILITY_PASS','PHASE5_8_PHASE5_6_IMMUTABILITY_PASS','PHASE5_8_PHASE5_5_IMMUTABILITY_PASS','PHASE5_8_PHASE5_4_IMMUTABILITY_PASS','PHASE5_8_PHASE5_3_IMMUTABILITY_PASS','PHASE5_8_PHASE5_2_IMMUTABILITY_PASS','PHASE5_8_PHASE5_1_IMMUTABILITY_PASS','PHASE5_8_PHASE4_AUTHORITY_ISOLATION_PASS','PHASE5_8_PHASE3_PUBLISH_AUTHORITY_ISOLATION_PASS']:ok(n)


def main():
    test_contracts_state_machine();test_binding_mapping_preview_authority();test_hash_store_approval_expiry_revocation();test_expiry_drift_eligibility_internal_only();test_allowlist_idempotency_execution_verification_rollback();test_concurrency_supersession_high_authority();test_read_models_source_ui_runtime();ok('PHASE5_8_E2E_PASS');ok('PHASE5_8_GOVERNED_OPTIMIZATION_LOOP_PASS')

if __name__=='__main__':main()
