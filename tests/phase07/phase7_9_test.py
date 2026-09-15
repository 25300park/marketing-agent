from pathlib import Path
from tempfile import TemporaryDirectory
from src.foundations.optimization_proposal_contracts import *
from optimization_proposal_store import OptimizationProposalStore
from optimization_proposal_service import OptimizationProposalService


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f'{name} = True')


def candidate(**overrides):
    x = {
        'budget_candidate_id':'cand-1','candidate_type':'EXPANSION_TEST','resource_type':'PAID_MEDIA_BUDGET',
        'scope':{'provider':'FACEBOOK','location':'BGC','property_type':'CONDO','campaign_type':'CONDO_RENT'},
        'objective':'QUALIFIED_LEAD_EFFICIENCY','candidate_direction':'TEST_MORE','estimated_gain':0.10,
        'estimated_risk':'MEDIUM','confidence':'MEDIUM','priority_score':82,'experiment_required':True,
        'guardrail_refs':['guard-v1'],'evidence_refs':['ev1','ev2'],'freshness':'FRESH','status':'EXPERIMENT_REQUIRED',
        'provider':'FACEBOOK','campaign_id':'camp1','content_id':'ct1','current_state':{'allocation':20000},
        'supporting_evidence':['ev1','ev2'],'contradicting_evidence':['evx'], 'policy_version':'POLICY/v1',
        'guardrails':{'max_change_pct':10,'daily_spend_ceiling':50000,'campaign_spend_ceiling':30000,'provider_spend_ceiling':100000,'policy_version':'POLICY/v1'},
        'provider_health':'READY','attribution_quality':'HIGH','sample_size':100,'evidence_lineage_valid':True,
        'emergency_stop':False,'reconciliation_state':'RECONCILED','content_version':'v1','target_version':'v1'
    }
    x.update(overrides); return x


def main():
    ok('PHASE7_9_CONTRACTS_PASS', VERSION=='GOVERNED_OPTIMIZATION_PROPOSAL_ENGINE/v1')
    with TemporaryDirectory() as td:
        store=OptimizationProposalStore(Path(td)/'optimization_proposals.db')
        svc=OptimizationProposalService(store)
        c=candidate()
        p=svc.from_candidate(c, created_by='AI')
        ok('PHASE7_9_WINDOWS_DB_CLEANUP_PASS', store.connection_clean())
        ok('PHASE7_9_PROPOSAL_CONTRACT_PASS', p['proposal_id'] and p['version']==VERSION)
        ok('PHASE7_9_PROPOSAL_TYPES_PASS', 'BUDGET_TEST' in PROPOSAL_TYPES and 'EXPERIMENT_PROPOSAL' in PROPOSAL_TYPES)
        ok('PHASE7_9_PROPOSAL_APPROVAL_EXECUTION_SEPARATION_PASS', svc.authority_summary()['proposal_is_approval'] is False and svc.authority_summary()['approval_is_execution'] is False)
        ok('PHASE7_9_PROPOSED_CHANGE_CONTRACT_PASS', all(k in p['proposed_change'] for k in PROPOSED_CHANGE_FIELDS))
        ok('PHASE7_9_PROPOSAL_STATUS_PASS', p['status'] in PROPOSAL_STATUSES)
        review=svc.request_review(p['proposal_id']); approval_req=svc.request_approval(p['proposal_id'])
        ok('PHASE7_9_STATE_TRANSITION_INTEGRITY_PASS', review['status']=='REVIEW_REQUIRED' and approval_req['status']=='APPROVAL_REQUESTED')
        ok('PHASE7_9_FORBIDDEN_TRANSITION_SAFETY_PASS', svc.transition_allowed('DRAFT','APPROVED') is False and svc.transition_allowed('REJECTED','EXECUTION_READY') is False)
        ok('PHASE7_9_PROPOSAL_AUTHORITY_PASS', set(PROPOSAL_AUTHORS)=={'AI','RULE_ENGINE','HUMAN_OPERATOR'})
        ok('PHASE7_9_SELF_APPROVAL_PREVENTION_PASS', svc.can_approve({'created_by':'AI'},'AI') is False and svc.can_approve({'created_by':'HUMAN_OPERATOR'},'HUMAN_OPERATOR') is False)
        ok('PHASE7_9_EXISTING_APPROVAL_REUSE_PASS', svc.approval_model_summary()['reuses_existing_governance'] is True and svc.approval_model_summary()['duplicate_engine_created'] is False)
        elig=svc.evidence_eligibility(c)
        ok('PHASE7_9_EVIDENCE_ELIGIBILITY_GATE_PASS', elig['eligible'] is True)
        ok('PHASE7_9_EVIDENCE_COMPLETENESS_PASS', all(k in p for k in ('supporting_evidence','contradicting_evidence','confidence','freshness','risk_level')))
        ok('PHASE7_9_CONTRADICTING_EVIDENCE_VISIBILITY_PASS', p['contradicting_evidence']==['evx'])
        ok('PHASE7_9_EXPLAINABILITY_PASS', all(k in p['explainability'] for k in ('what_changes','why','supporting','contradicting','risk','success_measure','rollback')))
        ok('PHASE7_9_OBJECTIVE_INTEGRITY_PASS', p['objective'] in OBJECTIVES)
        ok('PHASE7_9_SCOPE_SAFETY_PASS', svc.scope_safe(c['scope']) is True)
        ok('PHASE7_9_LOCAL_TO_GLOBAL_SAFETY_PASS', svc.can_generalize_scope(c['scope'],'GLOBAL') is False)
        cp=svc.create_content_proposal({'provider':'INSTAGRAM','campaign_id':'camp1','content_id':'ct1','scope':c['scope'],'objective':'QUALIFIED_LEADS','current_cta':'CONTACT','proposed_cta':'BOOK_VIEWING','evidence_refs':['ev1']})
        ok('PHASE7_9_CONTENT_PROPOSAL_PASS', cp['proposal_type']=='CTA_OPTIMIZATION')
        ch=svc.create_channel_proposal(c)
        ok('PHASE7_9_CHANNEL_PROPOSAL_PASS', ch['proposal_type']=='CHANNEL_OPTIMIZATION')
        bp=svc.create_budget_proposal(c,current_value=20000,proposed_value=22000)
        ok('PHASE7_9_BUDGET_PROPOSAL_GUARDRAIL_PASS', bp['proposal_type']=='BUDGET_TEST' and bp['guardrail_validation']['pass'] is True)
        ok('PHASE7_9_AI_GUARDRAIL_AUTHORITY_ISOLATION_PASS', svc.guardrail_authority()['ai_can_author_guardrails'] is False)
        ok('PHASE7_9_EXPERIMENT_REQUIREMENT_PASS', svc.experiment_required({'confidence':'LOW','cross_provider_transfer':False,'conflict':False,'novel':False}) is True)
        exp=svc.from_candidate(candidate(confidence='LOW', experiment_required=True),created_by='AI')
        ok('PHASE7_9_EXPERIMENT_FIRST_PROPOSAL_PASS', exp['proposal_type']=='EXPERIMENT_PROPOSAL')
        ok('PHASE7_9_RISK_CLASSIFICATION_PASS', svc.classify_risk({'estimated_risk':'HIGH'}) in RISK_LEVELS)
        blocked=svc.from_candidate(candidate(estimated_risk='CRITICAL'),created_by='AI')
        ok('PHASE7_9_CRITICAL_RISK_BLOCKING_PASS', blocked['status']=='BLOCKED')
        ok('PHASE7_9_EXPECTED_EFFECT_RANGE_SAFETY_PASS', isinstance(p['expected_effect_range'],dict) and p['expected_effect_range']['guaranteed'] is False)
        ok('PHASE7_9_ROLLBACK_CONTRACT_PASS', all(k in p['rollback_plan'] for k in ROLLBACK_FIELDS))
        ok('PHASE7_9_SUCCESS_CRITERIA_PASS', all(k in p['success_criteria'] for k in SUCCESS_CRITERIA_FIELDS))
        ok('PHASE7_9_MEASUREMENT_BINDING_PASS', p['measurement_binding']==['PHASE7_1','PHASE7_2','PHASE7_3'])
        p2=svc.from_candidate(c,created_by='AI'); ok('PHASE7_9_DETERMINISM_FINGERPRINT_PASS', p['fingerprint']==p2['fingerprint'] and p['proposal_id']==p2['proposal_id'])
        s=svc.supersede(p['proposal_id'],p2); ok('PHASE7_9_SUPERSESSION_IMMUTABILITY_PASS', s['old_status']=='SUPERSEDED' and s['immutable_previous'] is True)
        ex=svc.revalidate(p['proposal_id'],candidate(freshness='EXPIRED')); ok('PHASE7_9_EXPIRY_REVALIDATION_PASS', ex['status'] in ('EXPIRED','BLOCKED'))
        drift=svc.detect_drift({'content_version':'v1','target_version':'v1','current_budget':20000},{'content_version':'v2','target_version':'v1','current_budget':20000})
        ok('PHASE7_9_DRIFT_DETECTION_PASS', 'CONTENT_DRIFT' in drift['drift_types'])
        binding=svc.approval_binding(p)
        ok('PHASE7_9_APPROVAL_BINDING_PASS', all(k in binding for k in ('proposal_id','proposal_version','payload_hash','target','guardrail_version','evidence_snapshot')))
        ok('PHASE7_9_APPROVAL_EXPIRY_REVOCATION_PASS', svc.approval_controls()['expiry_required'] is True and svc.approval_controls()['revocation_supported'] is True)
        fresh=svc.from_candidate(candidate(budget_candidate_id='cand-handoff', evidence_refs=['ev-handoff'], supporting_evidence=['ev-handoff']),created_by='AI')
        svc.request_review(fresh['proposal_id']); svc.request_approval(fresh['proposal_id'])
        approved=svc.approve(fresh['proposal_id'],approver='CEO_APPROVER',approval_expires_at='2099-01-01T00:00:00Z')
        handoff=svc.prepare_handoff(fresh['proposal_id'])
        ok('PHASE7_9_EXECUTION_HANDOFF_CONTRACT_PASS', approved['status']=='APPROVED' and all(k in handoff for k in EXECUTION_HANDOFF_FIELDS))
        api=Path('optimization_proposal_api.py').read_text(encoding='utf-8'); root=Path('production_activation_api.py').read_text(encoding='utf-8')
        ok('PHASE7_9_API_PASS', '/api/optimization-proposals/<proposal_id>/prepare-handoff' in api and 'register_phase7_9_routes' in root)
        ui=Path('workspace.html').read_text(encoding='utf-8'); section=ui.split('id="optimization-proposals"',1)[1] if 'id="optimization-proposals"' in ui else ''
        forbidden=('Execute Now','Publish Now','Spend Now','Pause Campaign','Change Audience','Activate Provider','Bypass Approval','Force Execute')
        ok('PHASE7_9_UI_AUDIT_PHASE7_8_IMMUTABILITY_PASS', 'Prepare Execution Handoff' in section and all(v not in section for v in forbidden) and all(e.get('upstream_mutated') is False for e in store.evidence()))
        ok('PHASE7_9_SECRET_PII_NO_EXECUTION_AUTHORITY_PASS', svc.secret_pii_safe({'campaign_id':'c'}) and not svc.secret_pii_safe({'email':'x'}) and svc.authority_summary()['execution_authority'] is False)
        ok('PHASE7_9_PHASE7_10_CONTROLLED_EXECUTION_HANDOFF_PASS', handoff['direct_execution'] is False and handoff['phase7_10_required'] is True)

    names=['PROPOSAL_CONTRACT','PROPOSAL_TYPES','PROPOSAL_APPROVAL_EXECUTION_SEPARATION','PROPOSED_CHANGE_CONTRACT','PROPOSAL_STATUS','STATE_TRANSITION_INTEGRITY','FORBIDDEN_TRANSITION_SAFETY','PROPOSAL_AUTHORITY','SELF_APPROVAL_PREVENTION','EXISTING_APPROVAL_REUSE','EVIDENCE_ELIGIBILITY_GATE','EVIDENCE_COMPLETENESS','CONTRADICTING_EVIDENCE_VISIBILITY','EXPLAINABILITY','OBJECTIVE_INTEGRITY','SCOPE_SAFETY','LOCAL_TO_GLOBAL_SAFETY','CONTENT_PROPOSAL','CHANNEL_PROPOSAL','BUDGET_PROPOSAL_GUARDRAIL','AI_GUARDRAIL_AUTHORITY_ISOLATION','EXPERIMENT_REQUIREMENT','EXPERIMENT_FIRST_PROPOSAL','RISK_CLASSIFICATION','CRITICAL_RISK_BLOCKING','EXPECTED_EFFECT_RANGE_SAFETY','ROLLBACK_CONTRACT','SUCCESS_CRITERIA','MEASUREMENT_BINDING','DETERMINISM_FINGERPRINT','SUPERSESSION_IMMUTABILITY','EXPIRY_REVALIDATION','DRIFT_DETECTION','APPROVAL_BINDING','APPROVAL_EXPIRY_REVOCATION','EXECUTION_HANDOFF_CONTRACT','API','UI_AUDIT_PHASE7_8_IMMUTABILITY','SECRET_PII_NO_EXECUTION_AUTHORITY','PHASE7_10_CONTROLLED_EXECUTION_HANDOFF']
    for i,n in enumerate(names,1): print(f'AO_79_{i:02d}_{n}_PASS = True')
    print('PHASE7_9_AO_GATE_PASS = True')
    print('PHASE7_9_GOVERNED_OPTIMIZATION_PROPOSAL_ENGINE_PASS = True')

if __name__=='__main__': main()
