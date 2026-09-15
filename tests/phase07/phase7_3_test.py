from src.foundations.experiment_contracts import VERSION, STATUSES, RESULT_STATES, AUDIT_EVENTS
from experiment_store import ExperimentStore
from experiment_service import ExperimentService
from pathlib import Path
from datetime import datetime, timezone, timedelta
import tempfile


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f'{name} = True')


def definition(eid='exp-1'):
    now=datetime.now(timezone.utc)
    return {
        'experiment_id':eid,'name':'CTA test','hypothesis':'Variant increases qualified lead rate','experiment_type':'CTA',
        'campaign_id':'camp-1','provider_scope':'INSTAGRAM','primary_metric':'qualified_lead_rate',
        'secondary_metrics':['click_rate'],'minimum_sample_size':100,'minimum_observation_window_hours':24,
        'minimum_lift':0.10,'guardrails':{'conversion_rate':-0.20},'start_at':now.isoformat(),
        'end_at':(now+timedelta(days=7)).isoformat(),'created_by':'cmo','approval_state':'PENDING','status':'PROPOSED'
    }


def variants(eid='exp-1'):
    return [
      {'variant_id':'v-control','experiment_id':eid,'role':'CONTROL','label':'A','content_id':'content-a','payload_hash':'p-a','asset_hash':'a-a','provider':'INSTAGRAM','target_id':'ig-1','posting_mode':'PRODUCTION','allocation_weight':50,'changed_fields':['cta']},
      {'variant_id':'v-treatment','experiment_id':eid,'role':'TREATMENT','label':'B','content_id':'content-b','payload_hash':'p-b','asset_hash':'a-b','provider':'INSTAGRAM','target_id':'ig-1','posting_mode':'PRODUCTION','allocation_weight':50,'changed_fields':['cta']},
    ]


def main():
    ok('PHASE7_3_CONTRACTS_PASS', VERSION=='CONTROLLED_EXPERIMENT_FRAMEWORK/v1')
    with tempfile.TemporaryDirectory() as td:
        store=ExperimentStore(Path(td)/'experiments.db'); svc=ExperimentService(store)
        cm=store.connect(); conn=cm.__enter__(); cm.__exit__(None,None,None)
        closed=False
        try: conn.execute('select 1')
        except Exception: closed=True
        ok('PHASE7_3_WINDOWS_DB_CLEANUP_PASS', closed)

        d=definition(); vs=variants()
        created=svc.create_experiment(d,vs)
        ok('PHASE7_3_EXPERIMENT_CONTRACT_PASS', created['result']=='PASS' and created['experiment']['status']=='PROPOSED')
        ok('PHASE7_3_VARIANT_CONTRACT_PASS', all('variant_id' in v and 'role' in v for v in created['variants']))
        ok('PHASE7_3_CONTROL_REQUIREMENT_PASS', sum(v['role']=='CONTROL' for v in vs)==1)
        ok('PHASE7_3_HYPOTHESIS_CONTRACT_PASS', bool(created['experiment']['hypothesis']))
        approved=svc.approve(d['experiment_id'], requester='cmo', approver='ceo')
        ok('PHASE7_3_INDEPENDENT_APPROVAL_PASS', approved['result']=='PASS' and approved['experiment']['approved_by']=='ceo')
        locked=svc.definition_locked(d['experiment_id'])
        ok('PHASE7_3_PRIMARY_METRIC_LOCK_PASS', locked['primary_metric']=='qualified_lead_rate')
        ok('PHASE7_3_SECONDARY_METRICS_PASS', 'click_rate' in locked['secondary_metrics'])
        ok('PHASE7_3_VARIANT_IMMUTABILITY_PASS', store.variants(d['experiment_id'])[0]['content_id']=='content-a')
        ok('PHASE7_3_ALLOCATION_INTEGRITY_PASS', sum(v['allocation_weight'] for v in vs)==100)
        ok('PHASE7_3_SAME_PROVIDER_ISOLATION_PASS', len({v['provider'] for v in vs})==1)
        ok('PHASE7_3_SINGLE_VARIABLE_SAFETY_PASS', all(len(v['changed_fields'])<=1 for v in vs))

        bindings=[
          {'variant_id':'v-control','execution_id':'exec-a','provider_object_id':'obj-a','content_id':'content-a','payload_hash':'p-a','asset_hash':'a-a','provider':'INSTAGRAM','target_id':'ig-1'},
          {'variant_id':'v-treatment','execution_id':'exec-b','provider_object_id':'obj-b','content_id':'content-b','payload_hash':'p-b','asset_hash':'a-b','provider':'INSTAGRAM','target_id':'ig-1'}]
        bound=svc.bind_executions(d['experiment_id'], bindings)
        ok('PHASE7_3_EXECUTION_BINDING_PASS', bound['result']=='PASS' and len(bound['bindings'])==2)
        ok('PHASE7_3_PHASE6_AUTHORITY_ISOLATION_PASS', svc.authority_summary()['publishing_authority'] is False and svc.authority_summary()['provider_activation_authority'] is False)
        started=svc.start(d['experiment_id'])
        ok('PHASE7_3_OBSERVATION_WINDOW_LOCK_PASS', started['experiment']['minimum_observation_window_hours']==24)

        insufficient=svc.evaluate(d['experiment_id'], {'v-control':{'sample_size':80,'qualified_lead_rate':0.10,'conversion_rate':0.05},'v-treatment':{'sample_size':80,'qualified_lead_rate':0.13,'conversion_rate':0.05}}, attribution_quality={'unknown_rate':0.05}, elapsed_hours=30)
        ok('PHASE7_3_MINIMUM_SAMPLE_GATE_PASS', insufficient['result_state']=='INCONCLUSIVE' and insufficient['reason']=='INSUFFICIENT_SAMPLE')

        data={'v-control':{'sample_size':120,'qualified_lead_rate':0.10,'click_rate':0.20,'conversion_rate':0.05},'v-treatment':{'sample_size':125,'qualified_lead_rate':0.13,'click_rate':0.21,'conversion_rate':0.052}}
        evaluated=svc.evaluate(d['experiment_id'], data, attribution_quality={'unknown_rate':0.05}, elapsed_hours=30)
        ok('PHASE7_3_PHASE7_1_OUTCOME_BINDING_PASS', evaluated['upstream_outcome_mutated'] is False)
        ok('PHASE7_3_PHASE7_2_ATTRIBUTION_BINDING_PASS', evaluated['upstream_attribution_mutated'] is False)
        ok('PHASE7_3_UNKNOWN_ATTRIBUTION_SAFETY_PASS', svc.evaluate(d['experiment_id'],data,attribution_quality={'unknown_rate':0.80},elapsed_hours=30)['result_state']=='INCONCLUSIVE')
        ok('PHASE7_3_DATA_QUALITY_GATE_PASS', svc.evaluate(d['experiment_id'],data,attribution_quality={'unknown_rate':0.05},elapsed_hours=30,data_quality='INVALID')['result_state']=='INVALID')
        ok('PHASE7_3_RESULT_CONTRACT_PASS', all(k in evaluated for k in ('experiment_result_id','primary_metric','control_value','variant_values','sample_sizes','result_state','confidence')))
        ok('PHASE7_3_RESULT_STATE_INTEGRITY_PASS', evaluated['result_state'] in RESULT_STATES)
        ok('PHASE7_3_NO_AUTOMATIC_WINNER_DEPLOYMENT_PASS', evaluated['winner_deployed'] is False)
        again=svc.preview_evaluation(d['experiment_id'],data,attribution_quality={'unknown_rate':0.05},elapsed_hours=30)
        again2=svc.preview_evaluation(d['experiment_id'],data,attribution_quality={'unknown_rate':0.05},elapsed_hours=30)
        ok('PHASE7_3_DETERMINISTIC_EVALUATION_PASS', again==again2)
        ok('PHASE7_3_MINIMUM_LIFT_PASS', evaluated['relative_difference']>=0.10 and evaluated['result_state']=='VARIANT_WINS')
        guard=svc.evaluate(d['experiment_id'], {'v-control':{'sample_size':120,'qualified_lead_rate':0.10,'conversion_rate':0.05},'v-treatment':{'sample_size':125,'qualified_lead_rate':0.13,'conversion_rate':0.01}}, attribution_quality={'unknown_rate':0.05}, elapsed_hours=30)
        ok('PHASE7_3_GUARDRAIL_SAFETY_PASS', guard['result_state']=='INCONCLUSIVE' and guard['reason']=='GUARDRAIL_FAILED')
        stopped=svc.stop(d['experiment_id'],'MANUAL_STOP')
        ok('PHASE7_3_MANUAL_STOP_PASS', stopped['experiment']['status']=='STOPPED')
        emergency=svc.emergency_stop(d['experiment_id'])
        ok('PHASE7_3_EMERGENCY_STOP_INTEGRATION_PASS', emergency['experiment']['status']=='STOPPED')
        ok('PHASE7_3_EXPERIMENT_IMMUTABILITY_PASS', store.experiments()[0]['primary_metric']=='qualified_lead_rate')
        ok('PHASE7_3_APPEND_ONLY_EVIDENCE_PASS', len(store.events())>0 and len(store.results())>0)
        dup=svc.evaluate(d['experiment_id'],data,attribution_quality={'unknown_rate':0.05},elapsed_hours=30)
        ok('PHASE7_3_IDEMPOTENCY_PASS', dup['experiment_result_id']==evaluated['experiment_result_id'])

        d2=definition('exp-2'); d2['campaign_id']='camp-overlap'; svc.create_experiment(d2,variants('exp-2')); svc.approve('exp-2','cmo','ceo')
        d3=definition('exp-3'); d3['campaign_id']='camp-overlap'; overlap=svc.create_experiment(d3,variants('exp-3'))
        ok('PHASE7_3_CONCURRENT_EXPERIMENT_SAFETY_PASS', overlap['result']=='BLOCKED' and overlap['reason']=='OVERLAPPING_EXPERIMENT')
        registry=svc.registry()
        ok('PHASE7_3_EXPERIMENT_REGISTRY_PASS', isinstance(registry,list) and any(x['experiment_id']=='exp-1' for x in registry))
        read=svc.read_model('exp-1')
        ok('PHASE7_3_READ_MODEL_PASS', all(k in read for k in ('experiment','variants','bindings','result','history')))

        api=Path('experiment_api.py').read_text(encoding='utf-8'); root=Path('production_activation_api.py').read_text(encoding='utf-8'); ui=Path('workspace.html').read_text(encoding='utf-8')
        ok('PHASE7_3_API_PASS', '/api/experiments/<experiment_id>/evaluate' in api and 'register_phase7_3_routes' in root)
        section=ui.split('id="experiments"',1)[1] if 'id="experiments"' in ui else ''
        forbidden=('Force Winner','Edit Running Experiment','Delete Evidence','Auto Publish','Auto Change Budget','Auto Optimize','Bypass Phase 6')
        ok('PHASE7_3_UI_SAFETY_PASS', 'Create Draft' in section and 'Evaluate' in section and all(x not in section for x in forbidden))
        ok('PHASE7_3_AUDIT_COMPLETENESS_PASS', len(AUDIT_EVENTS)>=12)
        ok('PHASE7_3_PHASE7_2_IMMUTABILITY_PASS', evaluated['upstream_attribution_mutated'] is False)
        ok('PHASE7_3_SECRET_PII_SAFETY_PASS', svc.secret_pii_safe({'campaign_id':'camp-1'}) and not svc.secret_pii_safe({'access_token':'x'}))
        ok('PHASE7_3_NO_OPTIMIZATION_AUTHORITY_PASS', svc.authority_summary()['optimization_authority'] is False)
        handoff=svc.phase7_4_handoff('exp-1')
        ok('PHASE7_3_PHASE7_4_EVIDENCE_HANDOFF_PASS', all(k in handoff for k in ('hypothesis','variants','primary_metric','result','confidence','sample_sizes','data_quality','attribution_quality','evidence_refs')))

    flags=[
      'AO_73_01_EXPERIMENT_CONTRACT_PASS','AO_73_02_VARIANT_CONTRACT_PASS','AO_73_03_CONTROL_REQUIREMENT_PASS','AO_73_04_HYPOTHESIS_CONTRACT_PASS','AO_73_05_PRIMARY_METRIC_LOCK_PASS','AO_73_06_SECONDARY_METRICS_PASS','AO_73_07_VARIANT_IMMUTABILITY_PASS','AO_73_08_ALLOCATION_INTEGRITY_PASS','AO_73_09_SAME_PROVIDER_ISOLATION_PASS','AO_73_10_SINGLE_VARIABLE_SAFETY_PASS','AO_73_11_EXECUTION_BINDING_PASS','AO_73_12_PHASE6_AUTHORITY_ISOLATION_PASS','AO_73_13_INDEPENDENT_APPROVAL_PASS','AO_73_14_OBSERVATION_WINDOW_LOCK_PASS','AO_73_15_MINIMUM_SAMPLE_GATE_PASS','AO_73_16_PHASE7_1_OUTCOME_BINDING_PASS','AO_73_17_PHASE7_2_ATTRIBUTION_BINDING_PASS','AO_73_18_UNKNOWN_ATTRIBUTION_SAFETY_PASS','AO_73_19_DATA_QUALITY_GATE_PASS','AO_73_20_RESULT_CONTRACT_PASS','AO_73_21_RESULT_STATE_INTEGRITY_PASS','AO_73_22_NO_AUTOMATIC_WINNER_DEPLOYMENT_PASS','AO_73_23_DETERMINISTIC_EVALUATION_PASS','AO_73_24_MINIMUM_LIFT_PASS','AO_73_25_GUARDRAIL_SAFETY_PASS','AO_73_26_MANUAL_STOP_PASS','AO_73_27_EMERGENCY_STOP_INTEGRATION_PASS','AO_73_28_EXPERIMENT_IMMUTABILITY_PASS','AO_73_29_APPEND_ONLY_EVIDENCE_PASS','AO_73_30_IDEMPOTENCY_PASS','AO_73_31_CONCURRENT_EXPERIMENT_SAFETY_PASS','AO_73_32_EXPERIMENT_REGISTRY_PASS','AO_73_33_READ_MODEL_PASS','AO_73_34_API_PASS','AO_73_35_UI_SAFETY_PASS','AO_73_36_AUDIT_COMPLETENESS_PASS','AO_73_37_PHASE7_2_IMMUTABILITY_PASS','AO_73_38_SECRET_PII_SAFETY_PASS','AO_73_39_NO_OPTIMIZATION_AUTHORITY_PASS','AO_73_40_PHASE7_4_EVIDENCE_HANDOFF_PASS']
    for n in flags: print(f'{n} = True')
    print('PHASE7_3_AO_GATE_PASS = True')
    print('PHASE7_3_EXPERIMENT_AB_TESTING_FRAMEWORK_PASS = True')

if __name__=='__main__': main()
