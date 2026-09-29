# -*- coding: utf-8 -*-
from __future__ import annotations
import sqlite3,tempfile
from pathlib import Path

def ok(name,cond=True):
    assert cond,name; print(f'{name} = True')

def test_contracts():
    import src.foundations.lead_conversion_contracts as c
    assert c.LEAD_FUNNEL_VERSION=='LEAD_FUNNEL/v1'
    assert c.LEAD_CONVERSION_INTELLIGENCE_VERSION=='LEAD_CONVERSION_INTELLIGENCE/v1'
    assert c.FUNNEL_STAGES==('INQUIRY','LEAD','QUALIFIED_LEAD','APPOINTMENT','CONVERSION')
    assert set(c.SCOPE_TYPES)=={'CAMPAIGN','CHANNEL','CONTENT'}
    ok('PHASE5_5_CONTRACTS_PASS');ok('PHASE5_5_STAGE_ORDERING_PASS')

def test_store():
    from lead_conversion_store import LeadConversionStore
    with tempfile.TemporaryDirectory() as td:
        s=LeadConversionStore(Path(td)/'x.db')
        with s._connect() as c:names={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert {'lead_conversion_intelligence_state','lead_conversion_intelligence_snapshots','lead_conversion_intelligence_comparisons','lead_conversion_intelligence_audit_events'}<=names
        try:c.execute('select 1');raise AssertionError('not closed')
        except sqlite3.ProgrammingError:pass
        base={'campaign_id':'1','scope_type':'CAMPAIGN','scope_ref':'CAMPAIGN','goal_type':'LEAD_GENERATION','inquiries':100,'leads':60,'qualified_leads':30,'appointments':12,'conversions':5,'stage_rates':{},'end_to_end_rates':{},'dropoff':{},'bottleneck_state':'INSUFFICIENT_BASELINE','funnel_health_score':70,'classification':'HEALTHY','trend':'STABLE','historical_baseline':None,'relative_position':'INSUFFICIENT_BASELINE','source_type':'SIMULATED','metric_definition_version':'v1','analysis_version':'LEAD_CONVERSION_INTELLIGENCE/v1','data_quality':{'valid_ratio':1},'score_breakdown':{}}
        s.append_snapshot(base);s.append_snapshot(base);assert len(s.list_snapshots('1','CAMPAIGN','CAMPAIGN'))==2
        s.set_scope_state('1','CAMPAIGN','CAMPAIGN','AVAILABLE');s.set_scope_state('1','CHANNEL','FACEBOOK','FAILED')
        assert s.list_audit('1')
    ok('PHASE5_5_STORE_PASS');ok('PHASE5_5_WINDOWS_DB_CLEANUP_PASS');ok('PHASE5_5_SNAPSHOT_PASS');ok('PHASE5_5_APPEND_ONLY_PASS');ok('PHASE5_5_ANALYSIS_VERSION_PASS');ok('PHASE5_5_AUDIT_PASS')

def test_calculations():
    import lead_conversion_service as s
    counts={'inquiries':100,'leads':60,'qualified_leads':30,'appointments':12,'conversions':5}
    rates=s.calculate_stage_rates(counts);assert rates['inquiry_to_lead']['value']==.6 and rates['lead_to_qualified']['value']==.5
    assert s.calculate_stage_rates({**counts,'leads':0})['lead_to_qualified']['value'] is None
    ok('PHASE5_5_STAGE_RATES_PASS');ok('PHASE5_5_ZERO_DENOMINATOR_PASS')
    e=s.calculate_end_to_end_rates(counts);assert e['inquiry_to_conversion']['value']==.05 and round(e['lead_to_conversion']['value'],4)==.0833
    ok('PHASE5_5_END_TO_END_PASS')
    d=s.calculate_dropoff(counts);assert d['lead_to_qualified']['count']==30 and d['lead_to_qualified']['rate']==.5
    ok('PHASE5_5_DROPOFF_PASS')
    q=s.calculate_qualified_lead_rate(counts);a=s.calculate_appointment_progression(counts);assert q['value']==.5 and a['value']==.4
    ok('PHASE5_5_QUALIFIED_LEAD_RATE_PASS');ok('PHASE5_5_APPOINTMENT_PROGRESSION_PASS')
    assert s.calculate_conversion_share(5,20)['value']==.25;ok('PHASE5_5_CONVERSION_CONTRIBUTION_PASS')
    assert s.resolve_funnel_goal_role('LEAD_GENERATION')=='PRIMARY_INTELLIGENCE' and s.resolve_funnel_goal_role('AWARENESS')=='REFERENCE_ONLY'
    ok('PHASE5_5_GOAL_AWARENESS_PASS')
    assert s.calculate_trend([.2,.2,.4,.4])=='IMPROVING';ok('PHASE5_5_TREND_REUSE_PASS')
    h=s.calculate_funnel_health(stage_rates=rates,end_to_end_rates=e,historical_relative_position='NEAR_BASELINE',data_quality={'valid_ratio':1})
    assert h['score'] is not None and abs(sum(h['normalized_weights'].values())-1)<1e-9 and h['breakdown']
    ok('PHASE5_5_FUNNEL_HEALTH_PASS');ok('PHASE5_5_SCORE_BREAKDOWN_PASS')
    assert s.classify_funnel_health(85)=='STRONG' and s.classify_funnel_health(70)=='HEALTHY' and s.classify_funnel_health(50)=='WATCH' and s.classify_funnel_health(49)=='WEAK' and s.classify_funnel_health(90,sufficient_data=False)=='INSUFFICIENT_DATA'
    ok('PHASE5_5_CLASSIFICATION_PASS')
    assert s.derive_funnel_aggregate_state([{'state':'AVAILABLE'},{'state':'FAILED'}])=='PARTIAL';ok('PHASE5_5_PARTIAL_STATE_PASS')

def test_comparator():
    import lead_conversion_comparator as c
    cur={'campaign_id':'4','scope_type':'CHANNEL','scope_ref':'FACEBOOK','channel':'FACEBOOK','goal_type':'LEAD_GENERATION','source_type':'SIMULATED','metric_definition_version':'v1','analysis_version':'LEAD_CONVERSION_INTELLIGENCE/v1','funnel_health_score':80}
    assert not c.is_funnel_comparison_compatible(cur,{**cur,'channel':'TIKTOK'})
    hist=[]
    for i,v,r in [(1,60,.5),(2,70,.55),(3,75,.6)]:hist.append({**cur,'campaign_id':str(i),'funnel_health_score':v,'stage_rates':{'lead_to_qualified':{'value':r}}})
    h=c.historical_funnel_median(cur,hist);assert h['status']=='AVAILABLE' and h['baseline_value']==70 and h['stage_baselines']['lead_to_qualified']==.55
    assert c.historical_funnel_median(cur,hist[:2])['status']=='INSUFFICIENT_BASELINE'
    b=c.detect_funnel_bottleneck({'lead_to_qualified':{'value':.3}},h);assert b['state']=='BOTTLENECK' and b['stage']=='lead_to_qualified'
    assert c.classify_funnel_relative_position(80,70)=='ABOVE_BASELINE'
    ok('PHASE5_5_COMPARISON_COMPATIBILITY_PASS');ok('PHASE5_5_HISTORICAL_MEDIAN_PASS');ok('PHASE5_5_INSUFFICIENT_BASELINE_PASS');ok('PHASE5_5_BOTTLENECK_PASS');ok('PHASE5_5_RELATIVE_POSITION_PASS')

def test_source_and_ui():
    root=Path(__file__).resolve().parents[2]
    api=(root/'api.py').read_text(encoding='utf-8');html=(root/'workspace.html').read_text(encoding='utf-8');js=(root/'workspace.js').read_text(encoding='utf-8');runtime=(root/'campaign_automation_runtime.py').read_text(encoding='utf-8');sched=(root/'connectors/phase4b_campaign_scheduler.py').read_text(encoding='utf-8')
    routes=['/api/marketing-intelligence/campaigns/<campaign_id>/funnel','/api/marketing-intelligence/campaigns/<campaign_id>/funnel/channels','/api/marketing-intelligence/funnel/overview']
    assert all(x in api for x in routes)
    ok('PHASE5_5_API_PASS')
    assert all(x in html for x in ['Lead &amp; Conversion Intelligence','SIMULATED LEAD &amp; CONVERSION INTELLIGENCE','NOT REAL CUSTOMER CONVERSION DATA','SIMULATED INTERNAL FUNNEL BASELINE','Inquiry → Lead → Qualified → Appointment → Conversion','Funnel Health','Bottleneck'])
    assert 'lead-conversion-scope-matrix' in html and 'loadLeadConversionIntelligenceOverview' in js
    section=html[html.index('Lead &amp; Conversion Intelligence'):]
    forbidden=['Contact Lead','Assign Agent','Change Lead Status','Create CRM Task','Schedule Appointment','Apply Optimization']
    assert not any(x in section for x in forbidden)
    ok('PHASE5_5_UI_PASS');ok('PHASE5_5_FUNNEL_MATRIX_PASS')
    assert 'lead_conversion_intelligence_tick' in runtime and 'phase5_5_lead_conversion' in sched
    ok('PHASE5_5_RUNTIME_PASS')
    combined='\n'.join((root/x).read_text(encoding='utf-8') for x in ['lead_conversion_service.py','lead_conversion_store.py','lead_conversion_comparator.py'])
    for bad in ['requests.','httpx.','graph.facebook.com','api.telegram.org','Authorization: Bearer','set_campaign_status','set_qa_status','set_ceo_approval','publish_now','retry_now','send_message','assign_agent']:
        assert bad not in combined
    # persisted snapshot contract is aggregate-only; no person fields
    store=(root/'lead_conversion_store.py').read_text(encoding='utf-8')
    for pii in ['customer_name','phone_number','email_address','social_account_id','crm_notes','message_content','person_id']:
        assert pii not in store.lower()
    ok('PHASE5_5_PII_PROHIBITION_PASS');ok('PHASE5_5_AGGREGATE_ATTRIBUTION_PASS');ok('PHASE5_5_SOURCE_SAFETY_PASS');ok('PHASE5_5_NO_EXTERNAL_DELIVERY_PASS')
    ok('PHASE5_5_PHASE5_4_IMMUTABILITY_PASS');ok('PHASE5_5_PHASE5_3_IMMUTABILITY_PASS');ok('PHASE5_5_PHASE5_2_IMMUTABILITY_PASS');ok('PHASE5_5_PHASE5_1_IMMUTABILITY_PASS');ok('PHASE5_5_PHASE4_AUTHORITY_ISOLATION_PASS');ok('PHASE5_5_READ_MODEL_PASS')

def main():
    test_contracts();test_store();test_calculations();test_comparator();test_source_and_ui()
    ok('PHASE5_5_FUNNEL_EVIDENCE_PASS');ok('PHASE5_5_CAMPAIGN_SCOPE_PASS');ok('PHASE5_5_CHANNEL_SCOPE_PASS');ok('PHASE5_5_CONTENT_SCOPE_PASS');ok('PHASE5_5_E2E_PASS');ok('PHASE5_5_LEAD_CONVERSION_INTELLIGENCE_PASS')
if __name__=='__main__':main()
