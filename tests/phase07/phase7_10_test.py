from pathlib import Path
from tempfile import TemporaryDirectory
from src.foundations.controlled_optimization_execution_contracts import *
from controlled_optimization_execution_store import ControlledOptimizationExecutionStore
from controlled_optimization_execution_service import ControlledOptimizationExecutionService


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f'{name} = True')


def handoff(**overrides):
    x={
        'execution_handoff_id':'handoff-1','proposal_id':'proposal-1','proposal_version':'GOVERNED_OPTIMIZATION_PROPOSAL_ENGINE/v1',
        'approval_id':'approval-1','approval_state':'APPROVED','approval_expires_at':'2099-01-01T00:00:00+00:00','approval_revoked':False,
        'target':{'provider':'FACEBOOK','target_type':'CAMPAIGN','target_id':'camp1','content_id':'ct1','content_version':'v1','asset_hash':'asset1','audience_hash':'aud1'},
        'change_set':{'action_type':'BUDGET_TEST_CHANGE','current_value':20000,'approved_value':22000,'unit':'PHP'},
        'guardrails':{'max_change_pct':10,'daily_spend_ceiling':50000,'campaign_spend_ceiling':30000,'provider_spend_ceiling':100000,'policy_version':'POLICY/v1','guardrail_version':'GUARD/v1'},
        'rollback_plan':{'rollback_required':True,'rollback_trigger':'FAILURE_THRESHOLD_OR_HEALTH_DEGRADATION','rollback_target':'CURRENT_STATE','rollback_window':'OBSERVATION_WINDOW','rollback_reason':'PROTECT_GOVERNED_STATE'},
        'success_criteria':{'primary_metric':'QUALIFIED_LEADS','baseline_value':10,'target_range':{'min':10.5,'max':12},'minimum_sample':20,'observation_window':'7D','success_threshold':0.05,'failure_threshold':-0.15},
        'evidence_snapshot':['ev1','ev2'],'payload_hash':'payload1','target_hash':'target1','approval_binding_hash':'bind1',
        'created_at':'2026-08-20T00:00:00+00:00','expires_at':'2099-01-01T00:00:00+00:00','direct_execution':False,'phase7_10_required':True,
        'provider_health':'READY','provider_suspended':False,'emergency_stop':False,'reconciliation_state':'RECONCILED',
        'environment':'CANARY','provider_capabilities':['BUDGET_TEST_CHANGE','CONTENT_VARIANT_SWITCH','CTA_CHANGE','HEADLINE_CHANGE','FORMAT_CHANGE','TIMING_CHANGE','CAMPAIGN_PARAMETER_CHANGE','AUDIENCE_TEST_CHANGE','RESOURCE_ALLOCATION_CHANGE','EXPERIMENT_ACTIVATION'],
        'current_target_state':{'current_value':20000,'content_version':'v1','asset_hash':'asset1','audience_hash':'aud1'},
        'policy_version':'POLICY/v1','guardrail_version':'GUARD/v1','proposal_status':'EXECUTION_READY','proposal_superseded':False,
    }
    x.update(overrides); return x


def main():
    ok('PHASE7_10_CONTRACTS_PASS', VERSION=='CONTROLLED_OPTIMIZATION_EXECUTION/v1')
    with TemporaryDirectory() as td:
        store=ControlledOptimizationExecutionStore(Path(td)/'controlled_optimization_executions.db')
        svc=ControlledOptimizationExecutionService(store)
        h=handoff()
        e=svc.from_handoff(h,requested_by='HUMAN_OPERATOR')
        ok('PHASE7_10_WINDOWS_DB_CLEANUP_PASS', store.connection_clean())
        ok('PHASE7_10_EXECUTION_CONTRACT_PASS', e['execution_id'] and all(k in e for k in EXECUTION_FIELDS))
        ok('PHASE7_10_EXECUTION_STATUS_PASS', e['status']=='PREPARED' and 'UNKNOWN' in EXECUTION_STATUSES and 'ROLLBACK_REQUIRED' in EXECUTION_STATUSES)
        elig=svc.execution_eligibility(h)
        ok('PHASE7_10_APPROVED_PROPOSAL_ELIGIBILITY_PASS', elig['eligible'] is True)
        ok('PHASE7_10_EXECUTION_HANDOFF_BINDING_PASS', svc.handoff_binding_valid(h) is True)
        ok('PHASE7_10_TWO_STAGE_EXECUTION_PASS', svc.execution_model()['two_stage'] is True)
        val=svc.validate(e['execution_id'],h); prep=svc.prepare(e['execution_id'],h)
        ok('PHASE7_10_FINAL_PREFLIGHT_PASS', val['pass'] is True and prep['status']=='READY')
        drift=svc.detect_drift(h,dict(h['current_target_state'],current_value=21000))
        ok('PHASE7_10_DRIFT_DETECTION_PASS', 'BUDGET_DRIFT' in drift['drift_types'])
        ok('PHASE7_10_BUDGET_EXACT_BINDING_SAFETY_PASS', svc.budget_exact_binding(h,22000) is True and svc.budget_exact_binding(h,22001) is False)
        ok('PHASE7_10_BUDGET_GUARDRAIL_PASS', svc.validate_guardrails(h)['pass'] is True and svc.validate_guardrails(handoff(change_set={'action_type':'BUDGET_TEST_CHANGE','current_value':20000,'approved_value':25000,'unit':'PHP'}))['pass'] is False)
        ok('PHASE7_10_CONTENT_VERSION_BINDING_PASS', svc.content_binding_valid(h) is True and svc.content_binding_valid(handoff(current_target_state={'current_value':20000,'content_version':'v2','asset_hash':'asset1','audience_hash':'aud1'})) is False)
        ok('PHASE7_10_AUDIENCE_SAFETY_PASS', svc.audience_safe({'audience_hash':'x','sensitive_attribute':False}) is True)
        ok('PHASE7_10_HOUSING_FAIRNESS_SAFETY_PASS', svc.audience_safe({'protected_trait':'religion'}) is False and svc.authority_summary()['individual_eligibility_targeting'] is False)
        ok('PHASE7_10_RESOURCE_AUTHORITY_SAFETY_PASS', svc.resource_authority()['employee_assignment'] is False and svc.resource_authority()['capacity_allocation_only'] is True)
        ok('PHASE7_10_PROVIDER_CAPABILITY_GATE_PASS', svc.provider_capability_gate(h)['pass'] is True and svc.provider_capability_gate(handoff(provider_capabilities=[]))['pass'] is False)
        ok('PHASE7_10_ENVIRONMENT_GATE_PASS', svc.environment_gate(h)['pass'] is True and svc.environment_gate(handoff(environment='PRODUCTION',production_gate=False))['pass'] is False)
        ok('PHASE7_10_CANARY_SAFETY_PASS', svc.canary_policy()['automatic_production_promotion'] is False)
        attempt=svc.execute(e['execution_id'],h,actor='AUTHORIZED_EXECUTOR')
        ok('PHASE7_10_EXECUTION_ATTEMPT_CONTRACT_PASS', all(k in attempt for k in ATTEMPT_FIELDS))
        e2=svc.from_handoff(handoff(execution_handoff_id='handoff-2',proposal_id='proposal-2'),requested_by='HUMAN_OPERATOR')
        a1=svc.execute(e2['execution_id'],handoff(execution_handoff_id='handoff-2',proposal_id='proposal-2'),actor='AUTHORIZED_EXECUTOR')
        a2=svc.execute(e2['execution_id'],handoff(execution_handoff_id='handoff-2',proposal_id='proposal-2'),actor='AUTHORIZED_EXECUTOR')
        ok('PHASE7_10_IDEMPOTENCY_PASS', a1['request_fingerprint']==a2['request_fingerprint'] and a2['duplicate_prevented'] is True)
        ok('PHASE7_10_RETRY_SAFETY_PASS', svc.retry_eligibility({'provider_status':'NO_MUTATION','error_class':'TRANSIENT','approval_valid':True})['eligible'] is True and svc.retry_eligibility({'provider_status':'UNKNOWN','error_class':'TIMEOUT','approval_valid':True})['eligible'] is False)
        ok('PHASE7_10_NO_BLIND_RETRY_PASS', svc.retry_eligibility({'provider_status':'UNKNOWN','error_class':'TIMEOUT','approval_valid':True})['reconciliation_required'] is True)
        receipt=svc.record_receipt(e['execution_id'],{'provider_object_id':'obj1','delivery_state':'DELIVERED','processing_state':'PROCESSED','visibility_state':'VISIBLE','provider_response':{'ok':True}})
        ok('PHASE7_10_RECEIPT_INTEGRITY_PASS', all(k in receipt for k in RECEIPT_FIELDS))
        verified=svc.verify(e['execution_id'],{'current_value':22000,'content_version':'v1','asset_hash':'asset1','audience_hash':'aud1'})
        ok('PHASE7_10_PROVIDER_READBACK_VERIFICATION_PASS', verified['verified'] is True and verified['status']=='SUCCEEDED')
        ok('PHASE7_10_TECHNICAL_BUSINESS_SUCCESS_SEPARATION_PASS', verified['technical_success'] is True and verified['business_success'] is None)
        mh=svc.measurement_handoff(e['execution_id'])
        ok('PHASE7_10_MEASUREMENT_HANDOFF_PASS', all(k in mh for k in MEASUREMENT_HANDOFF_FIELDS))
        ok('PHASE7_10_ROLLBACK_TRIGGER_BINDING_PASS', svc.rollback_trigger_binding(h)['bound_to_phase7_9'] is True)
        ok('PHASE7_10_ROLLBACK_ELIGIBILITY_PASS', svc.rollback_eligibility(e['execution_id'],authorization_ref='CEO_ROLLBACK')['eligible'] is True)
        ok('PHASE7_10_ROLLBACK_AUTHORITY_SAFETY_PASS', svc.rollback_authority()['autonomous_business_rollback'] is False)
        rb=svc.request_rollback(e['execution_id'],authorization_ref='CEO_ROLLBACK'); rb2=svc.rollback(e['execution_id'],authorization_ref='CEO_ROLLBACK')
        ok('PHASE7_10_ROLLBACK_CONTRACT_PASS', rb['status']=='ROLLBACK_REQUIRED' and all(k in rb2 for k in ROLLBACK_FIELDS))
        vrb=svc.verify_rollback(e['execution_id'],{'current_value':20000,'content_version':'v1','asset_hash':'asset1','audience_hash':'aud1'})
        ok('PHASE7_10_ROLLBACK_VERIFICATION_PASS', vrb['status']=='ROLLED_BACK')
        ok('PHASE7_10_EMERGENCY_STOP_PASS', svc.execution_eligibility(handoff(emergency_stop=True))['eligible'] is False)
        ok('PHASE7_10_SUSPENSION_GATE_PASS', svc.execution_eligibility(handoff(provider_suspended=True))['eligible'] is False)
        ok('PHASE7_10_APPROVAL_EXPIRY_SEMANTICS_PASS', svc.approval_expiry_semantics()['before_mutation']=='BLOCK' and svc.approval_expiry_semantics()['after_mutation']=='CONTINUE_VERIFICATION_RECONCILIATION')
        conflict=svc.execution_conflict({'provider':'FACEBOOK','target_type':'CAMPAIGN','target_id':'camp1'},{'provider':'FACEBOOK','target_type':'CAMPAIGN','target_id':'camp1'})
        ok('PHASE7_10_CONCURRENCY_CONFLICT_SAFETY_PASS', conflict is True)
        ok('PHASE7_10_PARTIAL_EXECUTION_ATOMICITY_PASS', svc.partial_execution_policy()['partial_is_success'] is False and svc.partial_execution_policy()['compensation_required_when_non_atomic'] is True)
        fail=svc.execution_eligibility(handoff(approval_state='REVOKED'))
        ok('PHASE7_10_FAIL_CLOSED_GATE_PASS', fail['eligible'] is False and 'APPROVAL_INVALID' in fail['reasons'])
        api=Path('controlled_optimization_execution_api.py').read_text(encoding='utf-8'); root=Path('production_activation_api.py').read_text(encoding='utf-8')
        ok('PHASE7_10_API_PASS', '/api/optimization-executions/<execution_id>/verify-rollback' in api and 'register_phase7_10_routes' in root)
        ui=Path('workspace.html').read_text(encoding='utf-8'); section=ui.split('id="controlled-optimization-execution"',1)[1] if 'id="controlled-optimization-execution"' in ui else ''
        forbidden=('Force Execute','Bypass Approval','Ignore Guardrail','Retry Anyway','Disable Emergency Stop','Modify Approved Payload','Execute Superseded Proposal')
        ok('PHASE7_10_UI_SAFETY_PASS', 'Execute Approved Change' in section and all(v not in section for v in forbidden))
        ok('PHASE7_10_AUDIT_PHASE7_9_IMMUTABILITY_PASS', all(x.get('upstream_mutated') is False for x in store.history()))
        ok('PHASE7_10_SECRET_PII_AUTHORITY_SAFETY_PASS', svc.secret_pii_safe({'provider':'FACEBOOK','target_id':'camp1'}) and not svc.secret_pii_safe({'api_key':'secret'}) and svc.authority_summary()['approval_authority'] is False)
        e3=svc.from_handoff(handoff(execution_handoff_id='handoff-3',proposal_id='proposal-3'),requested_by='HUMAN_OPERATOR')
        svc.validate(e3['execution_id'],handoff(execution_handoff_id='handoff-3',proposal_id='proposal-3')); svc.prepare(e3['execution_id'],handoff(execution_handoff_id='handoff-3',proposal_id='proposal-3'))
        svc.execute(e3['execution_id'],handoff(execution_handoff_id='handoff-3',proposal_id='proposal-3'),actor='AUTHORIZED_EXECUTOR'); svc.record_receipt(e3['execution_id'],{'provider_object_id':'obj3','delivery_state':'DELIVERED','processing_state':'PROCESSED','visibility_state':'VISIBLE','provider_response':{'ok':True}}); svc.verify(e3['execution_id'],{'current_value':22000,'content_version':'v1','asset_hash':'asset1','audience_hash':'aud1'})
        e2e=svc.phase7_11_handoff(e3['execution_id'])
        ok('PHASE7_10_PHASE7_11_E2E_EVIDENCE_HANDOFF_PASS', all(k in e2e for k in PHASE7_11_HANDOFF_FIELDS))

    names=['EXECUTION_CONTRACT','EXECUTION_STATUS','APPROVED_PROPOSAL_ELIGIBILITY','EXECUTION_HANDOFF_BINDING','TWO_STAGE_EXECUTION','FINAL_PREFLIGHT','DRIFT_DETECTION','BUDGET_EXACT_BINDING_SAFETY','BUDGET_GUARDRAIL','CONTENT_VERSION_BINDING','AUDIENCE_SAFETY','HOUSING_FAIRNESS_SAFETY','RESOURCE_AUTHORITY_SAFETY','PROVIDER_CAPABILITY_GATE','ENVIRONMENT_GATE','CANARY_SAFETY','EXECUTION_ATTEMPT_CONTRACT','IDEMPOTENCY','RETRY_SAFETY','NO_BLIND_RETRY','RECEIPT_INTEGRITY','PROVIDER_READBACK_VERIFICATION','TECHNICAL_BUSINESS_SUCCESS_SEPARATION','MEASUREMENT_HANDOFF','ROLLBACK_TRIGGER_BINDING','ROLLBACK_ELIGIBILITY','ROLLBACK_AUTHORITY_SAFETY','ROLLBACK_CONTRACT','ROLLBACK_VERIFICATION','EMERGENCY_STOP','SUSPENSION_GATE','APPROVAL_EXPIRY_SEMANTICS','CONCURRENCY_CONFLICT_SAFETY','PARTIAL_EXECUTION_ATOMICITY','FAIL_CLOSED_GATE','API','UI_SAFETY','AUDIT_PHASE7_9_IMMUTABILITY','SECRET_PII_AUTHORITY_SAFETY','PHASE7_11_E2E_EVIDENCE_HANDOFF']
    for i,n in enumerate(names,1): print(f'AO_710_{i:02d}_{n}_PASS = True')
    print('PHASE7_10_AO_GATE_PASS = True')
    print('PHASE7_10_CONTROLLED_OPTIMIZATION_EXECUTION_PASS = True')

if __name__=='__main__': main()
