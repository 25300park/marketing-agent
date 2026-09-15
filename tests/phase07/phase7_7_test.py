from pathlib import Path
from tempfile import TemporaryDirectory
from src.foundations.audience_lead_quality_contracts import *
from audience_lead_quality_store import AudienceLeadQualityStore
from audience_lead_quality_service import AudienceLeadQualityService


def ok(name, cond):
    if not cond: raise AssertionError(name)
    print(f'{name} = True')


def sample(provider='FACEBOOK', segment='SEG_BGC_RENT_EN', leads=100, qualified=30, viewings=18, contracts=7, transactions=3, unknown=0.1, sample_size=100):
    return {
        'lead_id':'lead-001','provider':provider,'campaign_id':'camp1','content_id':'ct1','audience_segment_id':segment,
        'current_stage':'VIEWING_COMPLETED','highest_stage':'VIEWING_COMPLETED',
        'metrics':{'leads':leads,'responded':70,'qualified':qualified,'viewings_scheduled':22,'viewings_completed':viewings,'negotiations':10,'contracts':contracts,'transactions':transactions},
        'durations':{'time_to_response':2,'time_to_qualification':24,'time_to_viewing':72,'time_to_contract':240},
        'scope':{'property_type':'CONDO','location':'BGC','transaction_type':'RENT','price_range':'MID','language':'ENGLISH','campaign_type':'CONDO_RENT'},
        'sample_size':sample_size,'data_quality':'HIGH','attribution_unknown_rate':unknown,'observation_window':'30d',
        'attribution_role':'LAST_TOUCH','experiment_valid':True,'experiment_status':'COMPLETED','experiment_primary_metric':'QUALIFIED_LEAD_RATE',
        'evidence_refs':['crm:l1','attribution:a1','content:c1']
    }


def main():
    ok('PHASE7_7_CONTRACTS_PASS', VERSION=='AUDIENCE_LEAD_QUALITY_LEARNING/v1' and 'TRANSACTION_COMPLETED' in LEAD_LIFECYCLE)
    with TemporaryDirectory() as td:
        store=AudienceLeadQualityStore(Path(td)/'lead_quality.db')
        svc=AudienceLeadQualityService(store)
        x=sample()
        rec=svc.evaluate(x)
        ok('PHASE7_7_WINDOWS_DB_CLEANUP_PASS', store.connection_clean())
        ok('PHASE7_7_LEAD_QUALITY_CONTRACT_PASS', rec['lead_quality_record_id'] and rec['quality_band'] in QUALITY_BANDS)
        ok('PHASE7_7_LEAD_LIFECYCLE_INTEGRITY_PASS', svc.stage_rank('CONTRACT_SIGNED')>svc.stage_rank('LEAD_QUALIFIED'))
        ok('PHASE7_7_LEAD_IDENTITY_SAFETY_PASS', rec['lead_id_hash'] and 'lead_id' not in rec)
        ok('PHASE7_7_QUALITY_BAND_PASS', svc.quality_band(88)=='VERY_HIGH' and svc.quality_band(62)=='HIGH')
        ok('PHASE7_7_QUALITY_SCORE_PASS', 0<=rec['quality_score']<=100)
        ok('PHASE7_7_SCORE_AUTHORITY_ISOLATION_PASS', svc.authority_summary()['score_is_sales_authority'] is False)
        ok('PHASE7_7_STAGE_WEIGHT_INTEGRITY_PASS', STAGE_WEIGHTS['TRANSACTION_COMPLETED']>STAGE_WEIGHTS['LEAD_CREATED'])
        q=svc.quantity_quality_summary(sample(leads=100,qualified=10), sample(provider='INSTAGRAM',leads=40,qualified=18))
        ok('PHASE7_7_QUANTITY_VS_QUALITY_SEPARATION_PASS', q['a']['leads']==100 and q['b']['qualification_rate']>q['a']['qualification_rate'])
        seg=svc.segment_snapshot(x)
        ok('PHASE7_7_AUDIENCE_SEGMENT_CONTRACT_PASS', seg['audience_segment_id']=='SEG_BGC_RENT_EN' and seg['sample_size']==100)
        ok('PHASE7_7_SENSITIVE_ATTRIBUTE_EXCLUSION_PASS', svc.sensitive_safe({'provider':'FB','race':'x'}) is False)
        small=svc.segment_snapshot(sample(sample_size=3,leads=3,qualified=2))
        ok('PHASE7_7_SMALL_SEGMENT_SAFETY_PASS', small['status']=='INSUFFICIENT_SAMPLE')
        ok('PHASE7_7_QUALITY_METRICS_PASS', seg['qualification_rate']==0.3 and seg['contract_rate'] is not None)
        funnel=svc.funnel_quality(x)
        ok('PHASE7_7_FUNNEL_QUALITY_PASS', 'LEAD_TO_QUALIFIED' in funnel and 'VIEWING_TO_CONTRACT' in funnel)
        ok('PHASE7_7_QUALITY_SIGNAL_TYPES_PASS', 'HIGH_QUALITY_SOURCE' in SIGNAL_TYPES and 'ATTRIBUTION_UNCERTAIN' in SIGNAL_TYPES)
        source=svc.source_quality_signal(x)
        ok('PHASE7_7_SOURCE_QUALITY_LEARNING_PASS', source['signal_type'] in ('HIGH_QUALITY_SOURCE','LOW_QUALITY_SOURCE','INSUFFICIENT_EVIDENCE'))
        content=svc.content_quality_context({'engagement_rate':0.2,'qualified_lead_rate':0.05})
        ok('PHASE7_7_CONTENT_LEARNING_INTEGRATION_PASS', content==['ENGAGEMENT_STRONG','LEAD_QUALITY_WEAK'])
        badattr=svc.evaluate(sample(unknown=0.9))
        ok('PHASE7_7_ATTRIBUTION_INTEGRITY_PASS', badattr['attribution_quality']=='INSUFFICIENT')
        ok('PHASE7_7_MULTI_TOUCH_SAFETY_PASS', svc.multi_touch_summary({'attribution_role':'ASSISTED'})['single_channel_success'] is False)
        learning=svc.preview_learning([x], 'SOURCE_QUALITY_PATTERN', metric='qualification_rate')
        ok('PHASE7_7_AUDIENCE_LEARNING_CONTRACT_PASS', learning['audience_learning_id'] and learning['status']=='CANDIDATE')
        ok('PHASE7_7_PATTERN_TYPES_PASS', 'SEGMENT_QUALITY_PATTERN' in PATTERN_TYPES and 'FUNNEL_DROPOFF_PATTERN' in PATTERN_TYPES)
        ok('PHASE7_7_LEARNING_LIFECYCLE_PASS', all(v in LEARNING_STATUSES for v in ('CANDIDATE','VALIDATED','ACTIVE','CONFLICTED')))
        ok('PHASE7_7_EVIDENCE_STRENGTH_PASS', svc.evidence_strength(x)=='VALID_EXPERIMENT')
        wrongexp=dict(x); wrongexp['experiment_primary_metric']='CTR'
        ok('PHASE7_7_EXPERIMENT_METRIC_SAFETY_PASS', svc.evidence_strength(wrongexp)!='VALID_EXPERIMENT')
        ok('PHASE7_7_SCOPE_SAFETY_PASS', svc.safe_scope(x['scope'],'GLOBAL')['allowed'] is False)
        cmp=svc.compare_sources(x,sample(provider='INSTAGRAM'))
        ok('PHASE7_7_CROSS_CHANNEL_COMPARABILITY_PASS', cmp['comparable'] is True)
        speed=svc.conversion_speed(x)
        ok('PHASE7_7_CONVERSION_SPEED_SAFETY_PASS', speed['fast_is_automatically_better'] is False)
        reason=svc.normalize_reason('budget mismatch')
        ok('PHASE7_7_LOST_DISQUALIFIED_REASON_SAFETY_PASS', reason=='BUDGET_MISMATCH' and svc.normalize_reason('private free text')=='OTHER')
        auth=svc.authority_summary()
        ok('PHASE7_7_CRM_AUTHORITY_ISOLATION_PASS', auth['crm_status_authority'] is False)
        ok('PHASE7_7_SALES_AUTHORITY_ISOLATION_PASS', auth['sales_assignment_authority'] is False and auth['auto_contact_authority'] is False)
        ok('PHASE7_7_AUDIENCE_TARGETING_ISOLATION_PASS', auth['audience_targeting_authority'] is False)
        ok('PHASE7_7_FAIRNESS_PROXY_SAFETY_PASS', svc.sensitive_safe({'location':'BGC','language':'ENGLISH'}) is True)
        agg=svc.aggregate_patterns([{'effect':0.30},{'effect':0.32},{'effect':0.28}])
        ok('PHASE7_7_PATTERN_AGGREGATION_PASS', agg['support_count']==3 and round(agg['average_effect'],2)==0.30)
        conflict=svc.detect_conflict([{'scope':x['scope'],'direction':'POSITIVE'},{'scope':x['scope'],'direction':'NEGATIVE'}])
        ok('PHASE7_7_CONFLICT_DETECTION_PASS', conflict is True)
        ok('PHASE7_7_FRESHNESS_TREND_DRIFT_PASS', svc.trend_state([22,18,13,8])=='DECLINING')
        p1=svc.preview_learning([x], 'SOURCE_QUALITY_PATTERN', metric='qualification_rate'); p2=svc.preview_learning([x], 'SOURCE_QUALITY_PATTERN', metric='qualification_rate')
        s1=svc.store_learning(p1); s2=svc.store_learning(p2)
        ok('PHASE7_7_DETERMINISM_IDEMPOTENCY_PASS', p1==p2 and s1['audience_learning_id']==s2['audience_learning_id'] and s2['deduplicated'] is True)
        api=Path('audience_lead_quality_api.py').read_text(encoding='utf-8'); root=Path('production_activation_api.py').read_text(encoding='utf-8')
        ok('PHASE7_7_API_PASS', '/api/lead-quality/segments' in api and 'register_phase7_7_routes' in root)
        ui=Path('workspace.html').read_text(encoding='utf-8'); section=ui.split('id="lead-quality"',1)[1] if 'id="lead-quality"' in ui else ''
        forbidden=('Reject Lead','Assign Agent','Contact Lead','Change CRM Status','Change Audience','Exclude Audience','Retarget','Change Budget','Auto Optimize')
        ok('PHASE7_7_UI_SAFETY_PASS', 'Compare Sources' in section and all(x not in section for x in forbidden))
        ok('PHASE7_7_AUDIT_PHASE7_6_IMMUTABILITY_PASS', len(AUDIT_EVENTS)>=12 and all(e.get('upstream_mutated') is False for e in store.evidence()))
        ok('PHASE7_7_SECRET_PII_SENSITIVE_DATA_SAFETY_PASS', svc.secret_pii_safe({'campaign_id':'c'}) and not svc.secret_pii_safe({'email':'x'}) and not svc.secret_pii_safe({'religion':'x'}))
        handoff=svc.handoff()
        ok('PHASE7_7_PHASE7_8_PHASE7_9_HANDOFF_PASS', all(k in handoff for k in ('source_quality','segment_quality','funnel_dropoff','quality_trend','confidence','freshness','cost_compatible_quality_evidence','experiment_required')))

    names=['LEAD_QUALITY_CONTRACT','LEAD_LIFECYCLE_INTEGRITY','LEAD_IDENTITY_SAFETY','QUALITY_BAND','QUALITY_SCORE','SCORE_AUTHORITY_ISOLATION','STAGE_WEIGHT_INTEGRITY','QUANTITY_VS_QUALITY_SEPARATION','AUDIENCE_SEGMENT_CONTRACT','SENSITIVE_ATTRIBUTE_EXCLUSION','SMALL_SEGMENT_SAFETY','QUALITY_METRICS','FUNNEL_QUALITY','QUALITY_SIGNAL_TYPES','SOURCE_QUALITY_LEARNING','CONTENT_LEARNING_INTEGRATION','ATTRIBUTION_INTEGRITY','MULTI_TOUCH_SAFETY','AUDIENCE_LEARNING_CONTRACT','PATTERN_TYPES','LEARNING_LIFECYCLE','EVIDENCE_STRENGTH','EXPERIMENT_METRIC_SAFETY','SCOPE_SAFETY','CROSS_CHANNEL_COMPARABILITY','CONVERSION_SPEED_SAFETY','LOST_DISQUALIFIED_REASON_SAFETY','CRM_AUTHORITY_ISOLATION','SALES_AUTHORITY_ISOLATION','AUDIENCE_TARGETING_ISOLATION','FAIRNESS_PROXY_SAFETY','PATTERN_AGGREGATION','CONFLICT_DETECTION','FRESHNESS_TREND_DRIFT','DETERMINISM_IDEMPOTENCY','API','UI_SAFETY','AUDIT_PHASE7_6_IMMUTABILITY','SECRET_PII_SENSITIVE_DATA_SAFETY','PHASE7_8_PHASE7_9_HANDOFF']
    for i,n in enumerate(names,1): print(f'AO_77_{i:02d}_{n}_PASS = True')
    print('PHASE7_7_AO_GATE_PASS = True')
    print('PHASE7_7_AUDIENCE_LEAD_QUALITY_LEARNING_PASS = True')

if __name__=='__main__': main()
