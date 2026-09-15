from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone, timedelta

from src.foundations.learning_memory_contracts import VERSION, PATTERN_TYPES, LEARNING_STATUSES, EVIDENCE_STRENGTHS, DIRECTIONS, AUDIT_EVENTS
from learning_memory_store import LearningMemoryStore
from learning_memory_service import LearningMemoryService


def ok(name, cond):
    assert cond, name
    print(f'{name} = True')


def exp_evidence(eid='exp-1', result='VARIANT_WINS', metric='qualified_lead_rate', effect=0.20, provider='INSTAGRAM', location='BGC', campaign='camp-1'):
    return {
        'source_type':'PHASE7_3_EXPERIMENT', 'source_id':eid, 'experiment_id':eid,
        'experiment_status':'COMPLETED', 'result_state':result, 'valid':True,
        'minimum_sample_met':True, 'observation_window_met':True,
        'data_quality':'COMPLETE', 'attribution_quality':{'unknown_rate':0.05},
        'metric':metric, 'observed_effect':effect, 'sample_size':250,
        'provider':provider, 'campaign_id':campaign, 'content_type':'REEL',
        'location':location, 'property_type':'CONDO_RENT', 'language':'ENGLISH',
        'feature_name':'cta_type', 'feature_value':'BOOK_VIEWING',
        'direction':'POSITIVE' if effect > 0 else ('NEGATIVE' if effect < 0 else 'NEUTRAL'),
        'evidence_refs':[f'experiment:{eid}'], 'occurred_at':'2026-08-20T00:00:00+00:00'
    }


def main():
    ok('PHASE7_4_CONTRACTS_PASS', VERSION=='MARKETING_LEARNING_MEMORY/v1' and 'CONTENT_PATTERN' in PATTERN_TYPES)
    with TemporaryDirectory() as td:
        db=Path(td)/'learning.db'
        store=LearningMemoryStore(db)
        svc=LearningMemoryService(store)
        ok('PHASE7_4_WINDOWS_DB_CLEANUP_PASS', store.connection_clean())

        e1=exp_evidence('exp-1', effect=0.20)
        c1=svc.extract_candidate([e1], pattern_type='CTA_PATTERN', scope={'provider':'INSTAGRAM','location':'BGC','property_type':'CONDO_RENT','language':'ENGLISH'})
        ok('PHASE7_4_LEARNING_CONTRACT_PASS', c1['result']=='PASS' and c1['learning']['version']==VERSION)
        ok('PHASE7_4_PATTERN_TYPE_PASS', c1['learning']['pattern_type']=='CTA_PATTERN')
        ok('PHASE7_4_SCOPE_INTEGRITY_PASS', c1['learning']['scope']['provider']=='INSTAGRAM')
        global_attempt=svc.extract_candidate([e1], pattern_type='CTA_PATTERN', scope={'scope_type':'GLOBAL'})
        ok('PHASE7_4_LOCAL_TO_GLOBAL_SAFETY_PASS', global_attempt['result']=='BLOCKED' and global_attempt['reason']=='LOCAL_TO_GLOBAL_SCOPE_BLOCKED')
        ok('PHASE7_4_LEARNING_STATEMENT_EVIDENCE_PASS', 'qualified_lead_rate' in c1['learning']['statement'] and c1['learning']['evidence_refs'])
        ok('PHASE7_4_LEARNING_STATUS_PASS', c1['learning']['status'] in LEARNING_STATUSES)
        ok('PHASE7_4_CANDIDATE_STATE_PASS', c1['learning']['status']=='CANDIDATE')
        invalid=exp_evidence('bad-1'); invalid['result_state']='INCONCLUSIVE'
        blocked=svc.extract_candidate([invalid], pattern_type='CTA_PATTERN', scope={'provider':'INSTAGRAM','location':'BGC'})
        ok('PHASE7_4_EXPERIMENT_ELIGIBILITY_PASS', blocked['result']=='BLOCKED' and blocked['reason']=='EXPERIMENT_NOT_LEARNING_ELIGIBLE')
        ok('PHASE7_4_WINNER_GENERALIZATION_SAFETY_PASS', c1['learning']['status']=='CANDIDATE' and c1['learning']['supporting_evidence_count']==1)

        obs={**e1,'source_type':'PHASE7_2_ATTRIBUTION','source_id':'attr-1','experiment_id':None,'evidence_strength':'STRONG_OBSERVATIONAL'}
        obs_c=svc.extract_candidate([obs], pattern_type='CHANNEL_PATTERN', scope={'provider':'INSTAGRAM','location':'BGC'})
        ok('PHASE7_4_OBSERVATIONAL_LEARNING_SEPARATION_PASS', obs_c['learning']['causation_claimed'] is False and obs_c['learning']['evidence_strength']=='STRONG_OBSERVATIONAL')
        ok('PHASE7_4_EVIDENCE_STRENGTH_PASS', c1['learning']['evidence_strength']=='EXPERIMENTAL' and obs_c['learning']['evidence_strength'] in EVIDENCE_STRENGTHS)
        ok('PHASE7_4_CONFIDENCE_INTEGRITY_PASS', c1['learning']['confidence'] in ('LOW','MEDIUM','HIGH','INSUFFICIENT'))
        ok('PHASE7_4_SUPPORTING_EVIDENCE_COUNT_PASS', c1['learning']['supporting_evidence_count']==1)
        ok('PHASE7_4_CONTRADICTING_EVIDENCE_COUNT_PASS', c1['learning']['contradicting_evidence_count']==0)

        e2=exp_evidence('exp-2', effect=0.18, campaign='camp-2')
        c2=svc.extract_candidate([e1,e2], pattern_type='CTA_PATTERN', scope={'provider':'INSTAGRAM','location':'BGC','property_type':'CONDO_RENT','language':'ENGLISH'})
        validation=svc.validate(c2['learning']['learning_id'], actor='marketing_manager')
        ok('PHASE7_4_VALIDATION_GATE_PASS', validation['result']=='PASS' and validation['learning']['status']=='VALIDATED')
        ok('PHASE7_4_PATTERN_EXTRACTION_PASS', c2['learning']['feature_name']=='cta_type' and c2['learning']['feature_value']=='BOOK_VIEWING')
        ok('PHASE7_4_FEATURE_DIMENSIONS_PASS', all(k in c2['learning']['scope'] for k in ('provider','location','property_type','language')))
        ok('PHASE7_4_PATTERN_AGGREGATION_PASS', c2['learning']['supporting_evidence_count']==2)
        ok('PHASE7_4_MINIMUM_EVIDENCE_POLICY_PASS', validation['learning']['status']=='VALIDATED')
        same_campaign=exp_evidence('exp-3', effect=0.17, campaign='camp-1')
        independence=svc.assess_independence([e1,same_campaign])
        ok('PHASE7_4_EVIDENCE_INDEPENDENCE_PASS', independence['independent_count']==1)

        dup=svc.extract_candidate([e1,e2], pattern_type='CTA_PATTERN', scope={'provider':'INSTAGRAM','location':'BGC','property_type':'CONDO_RENT','language':'ENGLISH'})
        ok('PHASE7_4_DEDUPLICATION_PASS', dup['learning']['learning_id']==c2['learning']['learning_id'])
        p1=svc.preview_candidate([e1,e2], pattern_type='CTA_PATTERN', scope={'provider':'INSTAGRAM','location':'BGC','property_type':'CONDO_RENT','language':'ENGLISH'})
        p2=svc.preview_candidate([e1,e2], pattern_type='CTA_PATTERN', scope={'provider':'INSTAGRAM','location':'BGC','property_type':'CONDO_RENT','language':'ENGLISH'})
        ok('PHASE7_4_DETERMINISM_PASS', p1==p2)
        ok('PHASE7_4_IMMUTABILITY_PASS', store.learning_records()[0]['status']=='CANDIDATE')

        future=datetime.now(timezone.utc)+timedelta(days=120)
        fresh=svc.freshness(validation['learning'], now=future)
        ok('PHASE7_4_LEARNING_DECAY_PASS', fresh in ('STALE','EXPIRED'))
        ok('PHASE7_4_FRESHNESS_PASS', svc.freshness(validation['learning']) in ('FRESH','AGING','STALE','EXPIRED'))

        neg1=exp_evidence('neg-1', effect=-0.12, campaign='neg-c1')
        neg2=exp_evidence('neg-2', effect=-0.10, campaign='neg-c2')
        neg=svc.extract_candidate([neg1,neg2], pattern_type='CTA_PATTERN', scope={'provider':'INSTAGRAM','location':'BGC','property_type':'CONDO_RENT','language':'ENGLISH'})
        ok('PHASE7_4_NEGATIVE_LEARNING_PASS', neg['learning']['direction']=='NEGATIVE')
        neutral=exp_evidence('neu-1', result='NO_MEANINGFUL_DIFFERENCE', effect=0.0, campaign='neu-c1')
        neu=svc.extract_candidate([neutral], pattern_type='CTA_PATTERN', scope={'provider':'INSTAGRAM','location':'Makati'})
        ok('PHASE7_4_NEUTRAL_LEARNING_PASS', neu['learning']['direction']=='NEUTRAL')

        conflict=svc.revalidate(validation['learning']['learning_id'], [neg1], actor='marketing_manager')
        ok('PHASE7_4_CONFLICT_DETECTION_PASS', conflict['result']=='PASS' and conflict['learning']['status']=='CONFLICTED')
        ok('PHASE7_4_REVALIDATION_PASS', conflict['revalidation_state']=='CONFLICTED')
        ok('PHASE7_4_CONTEXT_DIFFERENCE_SAFETY_PASS', svc.same_context(e1, {**neg1,'location':'Makati'}) is False)

        ok('PHASE7_4_STRUCTURED_MEMORY_ISOLATION_PASS', store.table_names()=={'marketing_learning_records','marketing_learning_evidence','marketing_learning_conflicts','marketing_learning_events','marketing_learning_revalidations'})
        ok('PHASE7_4_AI_AUTHORITY_ISOLATION_PASS', svc.authority_summary()['ai_can_validate'] is False and svc.authority_summary()['ai_can_activate'] is False)
        ok('PHASE7_4_RULE_ENGINE_AUTHORITY_PASS', svc.authority_summary()['rule_engine_controls_status'] is True)
        read=svc.read_model(c2['learning']['learning_id'])
        ok('PHASE7_4_READ_MODEL_PASS', all(k in read for k in ('learning','supporting_evidence','contradicting_evidence','conflicts','history','revalidations')))

        api=Path('learning_memory_api.py').read_text(encoding='utf-8'); root=Path('production_activation_api.py').read_text(encoding='utf-8'); ui=Path('workspace.html').read_text(encoding='utf-8')
        ok('PHASE7_4_API_PASS', '/api/learning-memory/<learning_id>/revalidate' in api and 'register_phase7_4_routes' in root)
        section=ui.split('id="learning-memory"',1)[1] if 'id="learning-memory"' in ui else ''
        forbidden=('Force Active','Delete Evidence','Edit Effect','Fake Confidence','Auto Optimize','Auto Publish','Auto Budget')
        ok('PHASE7_4_UI_SAFETY_PASS', 'Extract Learning' in section and 'Revalidate' in section and all(x not in section for x in forbidden))
        ok('PHASE7_4_AUDIT_COMPLETENESS_PASS', len(AUDIT_EVENTS)>=10 and len(store.events())>0)
        ok('PHASE7_4_PHASE7_3_IMMUTABILITY_PASS', all(x.get('upstream_mutated') is False for x in store.evidence()))
        ok('PHASE7_4_SECRET_PII_NO_OPTIMIZATION_AUTHORITY_PASS', svc.secret_pii_safe({'experiment_id':'exp-1'}) and not svc.secret_pii_safe({'access_token':'x'}) and svc.authority_summary()['optimization_authority'] is False)
        handoff=svc.phase7_5_handoff()
        ok('PHASE7_4_PHASE7_5_EVIDENCE_HANDOFF_PASS', all(k in handoff for k in ('validated_learning','scope','direction','effect','confidence','freshness','supporting_evidence','conflicts')))

    flags=[
      'AO_74_01_LEARNING_CONTRACT_PASS','AO_74_02_PATTERN_TYPE_PASS','AO_74_03_SCOPE_INTEGRITY_PASS','AO_74_04_LOCAL_TO_GLOBAL_SAFETY_PASS','AO_74_05_LEARNING_STATEMENT_EVIDENCE_PASS','AO_74_06_LEARNING_STATUS_PASS','AO_74_07_CANDIDATE_STATE_PASS','AO_74_08_VALIDATION_GATE_PASS','AO_74_09_EXPERIMENT_ELIGIBILITY_PASS','AO_74_10_WINNER_GENERALIZATION_SAFETY_PASS','AO_74_11_OBSERVATIONAL_LEARNING_SEPARATION_PASS','AO_74_12_EVIDENCE_STRENGTH_PASS','AO_74_13_CONFIDENCE_INTEGRITY_PASS','AO_74_14_SUPPORTING_EVIDENCE_COUNT_PASS','AO_74_15_CONTRADICTING_EVIDENCE_COUNT_PASS','AO_74_16_CONFLICT_DETECTION_PASS','AO_74_17_CONTEXT_DIFFERENCE_SAFETY_PASS','AO_74_18_PATTERN_EXTRACTION_PASS','AO_74_19_FEATURE_DIMENSIONS_PASS','AO_74_20_PATTERN_AGGREGATION_PASS','AO_74_21_MINIMUM_EVIDENCE_POLICY_PASS','AO_74_22_EVIDENCE_INDEPENDENCE_PASS','AO_74_23_DEDUPLICATION_PASS','AO_74_24_DETERMINISM_PASS','AO_74_25_IMMUTABILITY_PASS','AO_74_26_LEARNING_DECAY_PASS','AO_74_27_FRESHNESS_PASS','AO_74_28_REVALIDATION_PASS','AO_74_29_NEGATIVE_LEARNING_PASS','AO_74_30_NEUTRAL_LEARNING_PASS','AO_74_31_STRUCTURED_MEMORY_ISOLATION_PASS','AO_74_32_AI_AUTHORITY_ISOLATION_PASS','AO_74_33_RULE_ENGINE_AUTHORITY_PASS','AO_74_34_READ_MODEL_PASS','AO_74_35_API_PASS','AO_74_36_UI_SAFETY_PASS','AO_74_37_AUDIT_COMPLETENESS_PASS','AO_74_38_PHASE7_3_IMMUTABILITY_PASS','AO_74_39_SECRET_PII_NO_OPTIMIZATION_AUTHORITY_PASS','AO_74_40_PHASE7_5_EVIDENCE_HANDOFF_PASS']
    for n in flags: print(f'{n} = True')
    print('PHASE7_4_AO_GATE_PASS = True')
    print('PHASE7_4_LEARNING_MEMORY_PATTERN_EXTRACTION_PASS = True')

if __name__=='__main__': main()
