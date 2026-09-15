from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone, timedelta

from src.foundations.cross_channel_intelligence_contracts import VERSION, SIGNAL_TYPES, OBJECTIVES, OPPORTUNITY_TYPES, AUDIT_EVENTS
from cross_channel_intelligence_store import CrossChannelIntelligenceStore
from cross_channel_intelligence_service import CrossChannelIntelligenceService


def ok(name, cond):
    assert cond, name
    print(f'{name} = True')


def evidence(provider='INSTAGRAM', ql=40, leads=100, cost=10000, views=1000, clicks=200, contracts=8, days=0, health='READY', location='BGC', campaign_type='CONDO_RENT'):
    t=(datetime(2026,8,20,tzinfo=timezone.utc)-timedelta(days=days)).isoformat()
    return {
        'provider':provider,'objective':'QUALIFIED_LEADS','campaign_id':f'{provider.lower()}-c1','content_id':f'{provider.lower()}-ct1',
        'scope':{'location':location,'property_type':'CONDO','transaction_type':'RENT','language':'ENGLISH','campaign_type':campaign_type},
        'metrics':{'views':views,'clicks':clicks,'leads':leads,'qualified_leads':ql,'contracts':contracts,'cost':cost},
        'sample_size':max(leads,1),'data_quality':'HIGH','freshness':'FRESH','attribution_unknown_rate':0.05,
        'provider_health':health,'observed_at':t,'experiment_valid':True,'learning_status':'VALIDATED',
        'learning_confidence':'HIGH','evidence_refs':[f'provider:{provider}:snapshot']
    }


def main():
    ok('PHASE7_5_CONTRACTS_PASS', VERSION=='CROSS_CHANNEL_OPTIMIZATION_INTELLIGENCE/v1' and 'CHANNEL_OUTPERFORMANCE' in SIGNAL_TYPES)
    with TemporaryDirectory() as td:
        store=CrossChannelIntelligenceStore(Path(td)/'cross_channel.db')
        svc=CrossChannelIntelligenceService(store)
        ok('PHASE7_5_WINDOWS_DB_CLEANUP_PASS', store.connection_clean())
        a=evidence('INSTAGRAM', ql=40, leads=100, cost=10000, contracts=8)
        b=evidence('FACEBOOK', ql=20, leads=100, cost=9000, contracts=5)
        comp=svc.compare_channels(a,b,'QUALIFIED_LEADS')
        ok('PHASE7_5_INTELLIGENCE_CONTRACT_PASS', svc.version==VERSION and comp['comparison_id'])
        ok('PHASE7_5_SIGNAL_TYPES_PASS', 'FUNNEL_WEAKNESS' in SIGNAL_TYPES and 'EXPERIMENT_REQUIRED' in SIGNAL_TYPES)
        ok('PHASE7_5_OBJECTIVE_INTEGRITY_PASS', comp['objective']=='QUALIFIED_LEADS' and 'REVENUE' in OBJECTIVES)
        ok('PHASE7_5_METRIC_NORMALIZATION_PASS', svc.metric_for_objective('QUALIFIED_LEADS')=='qualified_leads' and svc.safe_rate(None,2) is None)
        ok('PHASE7_5_CHANNEL_COMPARISON_CONTRACT_PASS', all(k in comp for k in ('provider_a','provider_b','absolute_delta','relative_delta','comparable')))
        bad=svc.compare_channels(a,{**b,'scope':{**b['scope'],'location':'MAKATI'}},'QUALIFIED_LEADS')
        ok('PHASE7_5_COMPARABILITY_GATE_PASS', bad['comparable'] is False and bad['reason']=='CONTEXT_MISMATCH')
        ok('PHASE7_5_CONTEXT_MATCHING_PASS', svc.context_compatible(a,b) is True and svc.context_compatible(a,{**b,'scope':{**b['scope'],'campaign_type':'LUXURY_SALE'}}) is False)
        ok('PHASE7_5_SCOPE_INTEGRITY_PASS', comp['scope']['location']=='BGC')
        intel=svc.evaluate([a,b], objective='QUALIFIED_LEADS')
        signals=intel['signals']
        ok('PHASE7_5_CHANNEL_OUTPERFORMANCE_PASS', any(x['signal_type']=='CHANNEL_OUTPERFORMANCE' and x['provider']=='INSTAGRAM' for x in signals))
        ok('PHASE7_5_CHANNEL_UNDERPERFORMANCE_PASS', any(x['signal_type']=='CHANNEL_UNDERPERFORMANCE' and x['provider']=='FACEBOOK' for x in signals))
        ok('PHASE7_5_BASELINE_INTEGRITY_PASS', all(x['baseline_type'] in ('PEER_CHANNEL','OWN_HISTORY','VALID_EXPERIMENT_CONTROL','VALIDATED_LEARNING') for x in signals if x['signal_type'].startswith('CHANNEL_')))
        transfer=svc.content_transfer_opportunity({'provider':'INSTAGRAM','target_provider':'FACEBOOK','learning_status':'VALIDATED','learning_confidence':'HIGH','evidence_refs':['learning:l1']})
        ok('PHASE7_5_CONTENT_TRANSFER_OPPORTUNITY_PASS', transfer['signal_type']=='CONTENT_TRANSFER_OPPORTUNITY')
        ok('PHASE7_5_CROSS_PROVIDER_TRANSFER_SAFETY_PASS', transfer['experiment_required'] is True and transfer['confidence']!='HIGH')
        funnel=svc.funnel_signals(evidence('INSTAGRAM',ql=5,leads=100,clicks=500,views=1000))
        ok('PHASE7_5_FUNNEL_INTELLIGENCE_PASS', any(x['stage']=='LEAD_TO_QUALIFIED' for x in funnel))
        ok('PHASE7_5_FUNNEL_WEAKNESS_PASS', any(x['signal_type']=='FUNNEL_WEAKNESS' for x in funnel))
        quality=svc.lead_quality_signal(a,b)
        ok('PHASE7_5_LEAD_QUALITY_INTELLIGENCE_PASS', quality['signal_type']=='LEAD_QUALITY_STRENGTH')
        ok('PHASE7_5_QUALITY_WEIGHTED_COMPARISON_PASS', svc.business_weight('TRANSACTIONS')>svc.business_weight('LEADS')>svc.business_weight('VIEWS'))
        ce=svc.cost_efficiency(a)
        ok('PHASE7_5_COST_EFFICIENCY_PASS', ce['cost_per_qualified_lead']==250.0)
        cheap_low=evidence('FACEBOOK',ql=2,leads=100,cost=1000,contracts=0)
        ok('PHASE7_5_COST_QUALITY_SAFETY_PASS', svc.cost_efficiency(cheap_low)['quality_adjusted'] is False)
        trend=svc.trend_state([8,7,5,3])
        ok('PHASE7_5_TREND_INTELLIGENCE_PASS', trend=='DECLINING')
        decline=svc.trend_signal('INSTAGRAM',[8,7,5,3])
        ok('PHASE7_5_PERFORMANCE_DECLINE_PASS', decline['signal_type']=='PERFORMANCE_DECLINE')
        ok('PHASE7_5_VOLATILITY_SAFETY_PASS', svc.trend_state([8,12,7,13])=='VOLATILE')
        opp=svc.create_opportunity(signals[0])
        ok('PHASE7_5_OPPORTUNITY_CONTRACT_PASS', all(k in opp for k in ('opportunity_id','signal_type','objective','priority_score','experiment_required')))
        ok('PHASE7_5_OPPORTUNITY_TYPES_PASS', opp['opportunity_type'] in OPPORTUNITY_TYPES)
        ok('PHASE7_5_NO_DIRECT_ACTION_PASS', svc.authority_summary()['direct_action_authority'] is False)
        ok('PHASE7_5_PRIORITY_SCORING_PASS', 0 <= opp['priority_score'] <= 100)
        ok('PHASE7_5_PRIORITY_AUTHORITY_ISOLATION_PASS', svc.authority_summary()['priority_score_is_execution_authority'] is False)
        ok('PHASE7_5_EVIDENCE_QUALITY_PASS', svc.evidence_quality(a) in ('HIGH','MEDIUM','LOW','INSUFFICIENT'))
        conflict=svc.adjust_for_conflict({'confidence':'HIGH','priority_score':90}, conflicts=2)
        ok('PHASE7_5_CONFLICT_HANDLING_PASS', conflict['priority_score']<90 and conflict['confidence']!='HIGH')
        unknown={**a,'attribution_unknown_rate':0.8}
        ok('PHASE7_5_UNKNOWN_ATTRIBUTION_SAFETY_PASS', svc.eligible_evidence(unknown)['eligible'] is False)
        health={**a,'provider_health':'HEALTH_BLOCKED'}
        ok('PHASE7_5_PROVIDER_HEALTH_INTEGRATION_PASS', svc.eligible_evidence(health)['reason']=='OPERATIONAL_EVIDENCE_CONTAMINATED')
        contaminated=svc.evaluate([health,b], objective='QUALIFIED_LEADS')
        ok('PHASE7_5_OPERATIONAL_CONTAMINATION_SAFETY_PASS', any(x['signal_type']=='OPERATIONAL_EVIDENCE_CONTAMINATED' for x in contaminated['signals']))
        ok('PHASE7_5_LEARNING_MEMORY_INTEGRATION_PASS', svc.learning_eligible({'status':'VALIDATED','confidence':'MEDIUM'}) and not svc.learning_eligible({'status':'CONFLICTED','confidence':'HIGH'}))
        ok('PHASE7_5_EXPERIMENT_INTEGRATION_PASS', svc.experiment_eligible({'status':'COMPLETED','valid':True,'result_state':'VARIANT_WINS'}) and not svc.experiment_eligible({'status':'INCONCLUSIVE','valid':True}))
        p1=svc.preview([a,b],'QUALIFIED_LEADS'); p2=svc.preview([a,b],'QUALIFIED_LEADS')
        stored1=svc.evaluate([a,b], objective='QUALIFIED_LEADS'); stored2=svc.evaluate([a,b], objective='QUALIFIED_LEADS')
        ok('PHASE7_5_DETERMINISM_IDEMPOTENCY_PASS', p1==p2 and stored1['intelligence_id']==stored2['intelligence_id'] and stored2['deduplicated'] is True)
        read=svc.read_model()
        ok('PHASE7_5_FRESHNESS_READ_MODEL_PASS', all(k in read for k in ('signals','opportunities','comparisons','history')) and all(x['freshness'] in ('FRESH','AGING','STALE','EXPIRED') for x in read['signals']))
        api=Path('cross_channel_intelligence_api.py').read_text(encoding='utf-8'); root=Path('production_activation_api.py').read_text(encoding='utf-8')
        ok('PHASE7_5_API_PASS', '/api/cross-channel-intelligence/opportunities' in api and 'register_phase7_5_routes' in root)
        ui=Path('workspace.html').read_text(encoding='utf-8'); section=ui.split('id="cross-channel-intelligence"',1)[1] if 'id="cross-channel-intelligence"' in ui else ''
        forbidden=('Increase Budget','Decrease Budget','Pause Channel','Publish Winner','Auto Optimize','Auto Create Live Campaign','Activate Provider','Force Recommendation')
        ok('PHASE7_5_UI_AUDIT_PHASE7_4_IMMUTABILITY_PASS', 'Compare Channels' in section and all(x not in section for x in forbidden) and len(AUDIT_EVENTS)>=10 and all(e.get('upstream_mutated') is False for e in store.evidence()))
        ok('PHASE7_5_SECRET_PII_NO_OPTIMIZATION_AUTHORITY_PASS', svc.secret_pii_safe({'campaign_id':'c1'}) and not svc.secret_pii_safe({'api_key':'secret'}) and svc.authority_summary()['optimization_authority'] is False)
        handoff=svc.handoff()
        ok('PHASE7_5_PHASE7_6_PHASE7_9_HANDOFF_PASS', all(k in handoff for k in ('content_signals','transfer_opportunities','format_signals','funnel_performance','ranked_intelligence','optimization_opportunities','confidence','freshness','risk','experiment_required')))

    flags=[
      'AO_75_01_INTELLIGENCE_CONTRACT_PASS','AO_75_02_SIGNAL_TYPES_PASS','AO_75_03_OBJECTIVE_INTEGRITY_PASS','AO_75_04_METRIC_NORMALIZATION_PASS','AO_75_05_CHANNEL_COMPARISON_CONTRACT_PASS','AO_75_06_COMPARABILITY_GATE_PASS','AO_75_07_CONTEXT_MATCHING_PASS','AO_75_08_SCOPE_INTEGRITY_PASS','AO_75_09_CHANNEL_OUTPERFORMANCE_PASS','AO_75_10_CHANNEL_UNDERPERFORMANCE_PASS','AO_75_11_BASELINE_INTEGRITY_PASS','AO_75_12_CONTENT_TRANSFER_OPPORTUNITY_PASS','AO_75_13_CROSS_PROVIDER_TRANSFER_SAFETY_PASS','AO_75_14_FUNNEL_INTELLIGENCE_PASS','AO_75_15_FUNNEL_WEAKNESS_PASS','AO_75_16_LEAD_QUALITY_INTELLIGENCE_PASS','AO_75_17_QUALITY_WEIGHTED_COMPARISON_PASS','AO_75_18_COST_EFFICIENCY_PASS','AO_75_19_COST_QUALITY_SAFETY_PASS','AO_75_20_TREND_INTELLIGENCE_PASS','AO_75_21_PERFORMANCE_DECLINE_PASS','AO_75_22_VOLATILITY_SAFETY_PASS','AO_75_23_OPPORTUNITY_CONTRACT_PASS','AO_75_24_OPPORTUNITY_TYPES_PASS','AO_75_25_NO_DIRECT_ACTION_PASS','AO_75_26_PRIORITY_SCORING_PASS','AO_75_27_PRIORITY_AUTHORITY_ISOLATION_PASS','AO_75_28_EVIDENCE_QUALITY_PASS','AO_75_29_CONFLICT_HANDLING_PASS','AO_75_30_UNKNOWN_ATTRIBUTION_SAFETY_PASS','AO_75_31_PROVIDER_HEALTH_INTEGRATION_PASS','AO_75_32_OPERATIONAL_CONTAMINATION_SAFETY_PASS','AO_75_33_LEARNING_MEMORY_INTEGRATION_PASS','AO_75_34_EXPERIMENT_INTEGRATION_PASS','AO_75_35_DETERMINISM_IDEMPOTENCY_PASS','AO_75_36_FRESHNESS_READ_MODEL_PASS','AO_75_37_API_PASS','AO_75_38_UI_AUDIT_PHASE7_4_IMMUTABILITY_PASS','AO_75_39_SECRET_PII_NO_OPTIMIZATION_AUTHORITY_PASS','AO_75_40_PHASE7_6_PHASE7_9_HANDOFF_PASS']
    for n in flags: print(f'{n} = True')
    print('PHASE7_5_AO_GATE_PASS = True')
    print('PHASE7_5_CROSS_CHANNEL_OPTIMIZATION_INTELLIGENCE_PASS = True')

if __name__=='__main__': main()
