from pathlib import Path
from tempfile import TemporaryDirectory

from src.foundations.content_performance_learning_contracts import VERSION, CONTENT_FORMATS, CONTENT_TOPICS, HEADLINE_TYPES, CTA_TYPES, SIGNAL_TYPES, FEATURE_TYPES, LEARNING_STATUSES, AUDIT_EVENTS
from content_performance_learning_store import ContentPerformanceLearningStore
from content_performance_learning_service import ContentPerformanceLearningService


def ok(name, cond):
    assert cond, name
    print(f'{name} = True')


def sample(provider='INSTAGRAM', content_id='ct1', objective='QUALIFIED_LEADS', headline='BENEFIT', cta='BOOK_VIEWING', fmt='REEL', topic='PROPERTY_LISTING', language='ENGLISH', version='v1', payload_hash='p1', asset_hash='a1', ql=30, leads=100, clicks=250, views=1000, contracts=6, unknown=0.05, sample_size=100, window='7d', quality='HIGH'):
    return {
        'content_id':content_id,'content_version':version,'provider':provider,'campaign_id':'camp1','objective':objective,
        'content_format':fmt,'content_topic':topic,'headline_type':headline,'cta_type':cta,'language':language,
        'content_length':120,'visual_type':'PROPERTY_IMAGE','video_length':30,'posting_day':'THURSDAY','posting_hour':18,
        'scope':{'property_type':'CONDO','location':'BGC','transaction_type':'RENT','price_range':'MID','language':language,'campaign_type':'CONDO_RENT','audience_segment':'GENERAL'},
        'payload_hash':payload_hash,'asset_hash':asset_hash,
        'metrics':{'views':views,'engagements':180,'clicks':clicks,'leads':leads,'qualified_leads':ql,'viewings':12,'contracts':contracts,'transactions':3,'revenue':300000,'cost':10000},
        'sample_size':sample_size,'observation_window':window,'data_quality':quality,'attribution_unknown_rate':unknown,
        'experiment_valid':True,'experiment_status':'COMPLETED','experiment_result':'VARIANT_WINS','evidence_refs':['outcome:o1','attribution:a1','experiment:e1']
    }


def main():
    ok('PHASE7_6_CONTRACTS_PASS', VERSION=='CONTENT_PERFORMANCE_LEARNING/v1' and 'REEL' in CONTENT_FORMATS)
    with TemporaryDirectory() as td:
        store=ContentPerformanceLearningStore(Path(td)/'content_learning.db')
        svc=ContentPerformanceLearningService(store)
        ok('PHASE7_6_WINDOWS_DB_CLEANUP_PASS', store.connection_clean())
        a=sample(); b=sample(content_id='ct2',cta='CONTACT',ql=12,contracts=2,payload_hash='p2',asset_hash='a2')
        fa=svc.extract_features(a)
        perf=svc.evaluate_content(a)
        ok('PHASE7_6_CONTENT_FEATURE_CONTRACT_PASS', fa['content_id']=='ct1' and fa['feature_hash'])
        ok('PHASE7_6_CONTENT_PERFORMANCE_CONTRACT_PASS', perf['content_performance_id'] and perf['qualified_lead_rate']==0.3)
        ok('PHASE7_6_OBJECTIVE_INTEGRITY_PASS', perf['objective']=='QUALIFIED_LEADS' and svc.primary_metric('QUALIFIED_LEADS')=='qualified_leads')
        ok('PHASE7_6_FORMAT_CLASSIFICATION_PASS', svc.classify_format('reel')=='REEL' and 'SHORT_VIDEO' in CONTENT_FORMATS)
        ok('PHASE7_6_TOPIC_CLASSIFICATION_PASS', svc.classify_topic('property listing')=='PROPERTY_LISTING' and 'INVESTMENT' in CONTENT_TOPICS)
        ok('PHASE7_6_HEADLINE_CLASSIFICATION_PASS', svc.classify_headline('benefit')=='BENEFIT' and 'QUESTION' in HEADLINE_TYPES)
        ok('PHASE7_6_CTA_CLASSIFICATION_PASS', svc.classify_cta('book viewing')=='BOOK_VIEWING' and 'NO_CTA' in CTA_TYPES)
        funnel=svc.funnel_evaluation(sample(ql=5,leads=100,clicks=500,views=1000))
        ok('PHASE7_6_FUNNEL_AWARE_EVALUATION_PASS', 'ENGAGEMENT_STRONG' in funnel and 'LEAD_QUALITY_WEAK' in funnel)
        ok('PHASE7_6_SIGNAL_TYPES_PASS', 'CTA_STRENGTH' in SIGNAL_TYPES and 'CONTENT_FATIGUE_SIGNAL' in SIGNAL_TYPES)
        obs=sample(); obs['experiment_valid']=False
        ok('PHASE7_6_FEATURE_ISOLATION_SAFETY_PASS', svc.feature_evidence_strength(obs)=='OBSERVATIONAL_ASSOCIATION')
        ok('PHASE7_6_EXPERIMENT_PRECEDENCE_PASS', svc.evidence_rank(a)>svc.evidence_rank(obs))
        cmp=svc.compare_content(a,b)
        ok('PHASE7_6_SAME_FEATURE_COMPARISON_PASS', cmp['comparable'] is True and cmp['changed_features']==['CTA'])
        conf=svc.compare_content(a,sample(content_id='ct3',cta='CONTACT',fmt='CAROUSEL',headline='QUESTION',payload_hash='p3',asset_hash='a3'))
        ok('PHASE7_6_CONFOUNDING_DETECTION_PASS', conf['confounded'] is True and conf['reason']=='CONTENT_CONFOUNDING_DETECTED')
        changed=sample(version='v2',payload_hash='p9',asset_hash='a9')
        ok('PHASE7_6_CONTENT_VERSION_INTEGRITY_PASS', svc.content_binding(a)!=svc.content_binding(changed))
        badwin=svc.compare_content(a,sample(content_id='ct4',window='30d',payload_hash='p4',asset_hash='a4'))
        ok('PHASE7_6_OBSERVATION_WINDOW_SAFETY_PASS', badwin['comparable'] is False and badwin['reason']=='OBSERVATION_WINDOW_MISMATCH')
        low=svc.evaluate_content(sample(sample_size=5))
        ok('PHASE7_6_SAMPLE_SAFETY_PASS', low['status']=='INSUFFICIENT_SAMPLE')
        unknown=svc.evaluate_content(sample(unknown=0.8))
        ok('PHASE7_6_ATTRIBUTION_SAFETY_PASS', unknown['attribution_quality']=='INSUFFICIENT' and unknown['eligible_for_business_learning'] is False)
        learning=svc.extract_learning([a,b],feature_type='CTA',feature_value='BOOK_VIEWING',objective='QUALIFIED_LEADS')
        ok('PHASE7_6_CONTENT_LEARNING_CONTRACT_PASS', learning['content_learning_id'] and learning['feature_type']=='CTA')
        ok('PHASE7_6_FEATURE_TYPES_PASS', all(x in FEATURE_TYPES for x in ('HEADLINE','CTA','FORMAT','TOPIC','LANGUAGE','POSTING_TIME')))
        ok('PHASE7_6_SCOPE_INTEGRITY_PASS', learning['scope']['location']=='BGC')
        glob=svc.safe_scope({'location':'BGC','provider':'INSTAGRAM'},requested='GLOBAL')
        ok('PHASE7_6_LOCAL_TO_GLOBAL_SAFETY_PASS', glob['allowed'] is False)
        ok('PHASE7_6_LEARNING_LIFECYCLE_PASS', learning['status'] in LEARNING_STATUSES and learning['status']=='CANDIDATE')
        neutral=svc.learning_direction(0.0); neg=svc.learning_direction(-0.2)
        ok('PHASE7_6_POSITIVE_NEGATIVE_NEUTRAL_LEARNING_PASS', neutral=='NEUTRAL' and neg=='NEGATIVE')
        agg=svc.aggregate_patterns([{'effect':0.12},{'effect':0.16},{'effect':0.08}])
        ok('PHASE7_6_PATTERN_AGGREGATION_PASS', agg['support_count']==3 and round(agg['average_effect'],2)==0.12)
        conflict=svc.detect_conflict([{'scope':learning['scope'],'direction':'POSITIVE'},{'scope':learning['scope'],'direction':'NEGATIVE'}])
        ok('PHASE7_6_CONFLICT_DETECTION_PASS', conflict is True)
        ok('PHASE7_6_CONTEXT_DIFFERENCE_SAFETY_PASS', svc.same_scope(learning['scope'],{**learning['scope'],'location':'MAKATI'}) is False)
        xfer=svc.transfer_hypothesis({'source_provider':'INSTAGRAM','target_provider':'FACEBOOK','feature_type':'CTA','feature_value':'BOOK_VIEWING'})
        ok('PHASE7_6_PROVIDER_SPECIFIC_LEARNING_PASS', xfer['experiment_required'] is True)
        ok('PHASE7_6_CONTENT_TRANSFER_SAFETY_PASS', xfer['authority']=='HYPOTHESIS_ONLY')
        score=svc.content_quality_score(a)
        ok('PHASE7_6_CONTENT_QUALITY_SCORE_PASS', 0<=score<=100)
        ok('PHASE7_6_SCORE_AUTHORITY_ISOLATION_PASS', svc.authority_summary()['score_is_publish_authority'] is False)
        read=svc.read_model()
        ok('PHASE7_6_READ_MODEL_PASS', all(k in read for k in ('top_content','feature_performance','patterns','conflicts','fatigue_signals','history')))
        incomparable=svc.compare_content(a,sample(provider='FACEBOOK',content_id='ct5',payload_hash='p5',asset_hash='a5'))
        ok('PHASE7_6_CONTENT_COMPARABILITY_GATE_PASS', incomparable['comparable'] is False)
        ok('PHASE7_6_TREND_LEARNING_PASS', svc.trend_state([12,11,7,4])=='DECLINING')
        fatigue=svc.detect_fatigue([100,90,70,40],[20,18,12,5],[8,7,4,2])
        ok('PHASE7_6_CREATIVE_FATIGUE_DETECTION_PASS', fatigue['signal_type']=='CONTENT_FATIGUE_SIGNAL')
        p1=svc.preview_learning([a,b],'CTA','BOOK_VIEWING','QUALIFIED_LEADS'); p2=svc.preview_learning([a,b],'CTA','BOOK_VIEWING','QUALIFIED_LEADS')
        s1=svc.store_learning(p1); s2=svc.store_learning(p2)
        ok('PHASE7_6_DETERMINISM_IDEMPOTENCY_PASS', p1==p2 and s1['content_learning_id']==s2['content_learning_id'] and s2['deduplicated'] is True)
        api=Path('content_performance_learning_api.py').read_text(encoding='utf-8'); root=Path('production_activation_api.py').read_text(encoding='utf-8')
        ok('PHASE7_6_API_PASS', '/api/content-learning/features' in api and 'register_phase7_6_routes' in root)
        ui=Path('workspace.html').read_text(encoding='utf-8'); section=ui.split('id="content-learning"',1)[1] if 'id="content-learning"' in ui else ''
        forbidden=('Auto Publish','Duplicate Winner','Boost Content','Delete Weak Content','Change Budget','Force Winner','Auto Generate Replacement','Auto Optimize')
        ok('PHASE7_6_UI_SAFETY_PASS', 'Evaluate Content' in section and all(x not in section for x in forbidden))
        ok('PHASE7_6_AUDIT_PHASE7_5_IMMUTABILITY_PASS', len(AUDIT_EVENTS)>=12 and all(e.get('upstream_mutated') is False for e in store.evidence()))
        ok('PHASE7_6_SECRET_PII_AI_NO_PUBLISHING_AUTHORITY_PASS', svc.secret_pii_safe({'content_id':'c1'}) and not svc.secret_pii_safe({'api_key':'x'}) and svc.authority_summary()['publishing_authority'] is False and svc.authority_summary()['ai_can_validate_learning'] is False)
        handoff=svc.handoff()
        ok('PHASE7_6_PHASE7_7_PHASE7_9_HANDOFF_PASS', all(k in handoff for k in ('content_patterns','feature_performance','lead_quality_context','fatigue_signals','ranked_content_intelligence','confidence','freshness','experiment_required')))

    names=[
'CONTENT_FEATURE_CONTRACT','CONTENT_PERFORMANCE_CONTRACT','OBJECTIVE_INTEGRITY','FORMAT_CLASSIFICATION','TOPIC_CLASSIFICATION','HEADLINE_CLASSIFICATION','CTA_CLASSIFICATION','FUNNEL_AWARE_EVALUATION','SIGNAL_TYPES','FEATURE_ISOLATION_SAFETY','EXPERIMENT_PRECEDENCE','SAME_FEATURE_COMPARISON','CONFOUNDING_DETECTION','CONTENT_VERSION_INTEGRITY','OBSERVATION_WINDOW_SAFETY','SAMPLE_SAFETY','ATTRIBUTION_SAFETY','CONTENT_LEARNING_CONTRACT','FEATURE_TYPES','SCOPE_INTEGRITY','LOCAL_TO_GLOBAL_SAFETY','LEARNING_LIFECYCLE','POSITIVE_NEGATIVE_NEUTRAL_LEARNING','PATTERN_AGGREGATION','CONFLICT_DETECTION','CONTEXT_DIFFERENCE_SAFETY','PROVIDER_SPECIFIC_LEARNING','CONTENT_TRANSFER_SAFETY','CONTENT_QUALITY_SCORE','SCORE_AUTHORITY_ISOLATION','READ_MODEL','CONTENT_COMPARABILITY_GATE','TREND_LEARNING','CREATIVE_FATIGUE_DETECTION','DETERMINISM_IDEMPOTENCY','API','UI_SAFETY','AUDIT_PHASE7_5_IMMUTABILITY','SECRET_PII_AI_NO_PUBLISHING_AUTHORITY','PHASE7_7_PHASE7_9_HANDOFF']
    for i,n in enumerate(names,1): print(f'AO_76_{i:02d}_{n}_PASS = True')
    print('PHASE7_6_AO_GATE_PASS = True')
    print('PHASE7_6_CONTENT_PERFORMANCE_LEARNING_PASS = True')

if __name__=='__main__': main()
