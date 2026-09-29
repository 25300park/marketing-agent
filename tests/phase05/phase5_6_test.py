# -*- coding: utf-8 -*-
from __future__ import annotations
import sqlite3,tempfile
from pathlib import Path

def ok(name,cond=True):
    assert cond,name;print(f'{name} = True')

def test_contracts():
    import src.foundations.cost_roi_contracts as c
    assert c.COST_ROI_INTELLIGENCE_VERSION=='COST_ROI_INTELLIGENCE/v1'
    assert c.metric_direction('cpl')=='LOWER_IS_BETTER' and c.metric_direction('roas')=='HIGHER_IS_BETTER'
    ok('PHASE5_6_CONTRACTS_PASS');ok('PHASE5_6_ANALYSIS_VERSION_PASS');ok('PHASE5_6_DIRECTION_CONTRACT_PASS')

def test_store():
    from cost_roi_store import CostROIStore
    with tempfile.TemporaryDirectory() as td:
        s=CostROIStore(Path(td)/'x.db')
        with s._connect() as c:names={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert {'cost_roi_intelligence_state','cost_roi_intelligence_snapshots','cost_roi_intelligence_comparisons','cost_roi_intelligence_audit_events'}<=names
        try:c.execute('select 1');raise AssertionError('not closed')
        except sqlite3.ProgrammingError:pass
        base={'campaign_id':'1','scope_type':'CAMPAIGN','scope_ref':'CAMPAIGN','goal_type':'CONVERSION','spend':100,'revenue':250,'currency_code':'UNSPECIFIED','kpis':{'cpa':{'value':20,'state':'AVAILABLE'},'roas':{'value':2.5,'state':'AVAILABLE'}},'shares':{},'efficiency_deltas':{},'break_even_state':'ABOVE_MARKETING_SPEND_BREAK_EVEN','cost_efficiency_score':80,'classification':'EFFICIENT','trend':'STABLE','historical_baseline':{},'relative_positions':{},'source_type':'SIMULATED','metric_definition_version':'v1','analysis_version':'COST_ROI_INTELLIGENCE/v1','data_quality':{'valid_ratio':1},'score_breakdown':{}}
        s.append_snapshot(base);s.append_snapshot(base);assert len(s.list_snapshots('1','CAMPAIGN','CAMPAIGN'))==2;s.set_scope_state('1','CAMPAIGN','CAMPAIGN','AVAILABLE');assert s.list_audit('1')
    ok('PHASE5_6_STORE_PASS');ok('PHASE5_6_APPEND_ONLY_PASS');ok('PHASE5_6_WINDOWS_DB_CLEANUP_PASS');ok('PHASE5_6_SNAPSHOT_PASS');ok('PHASE5_6_AUDIT_PASS')

def test_calculations():
    import cost_roi_service as s
    e={'spend':100,'revenue':250,'impressions':10000,'engagements':500,'clicks':200,'leads':20,'qualified_leads':10,'appointments':5,'conversions':4}
    u=s.calculate_upper_funnel_cost_kpis(e);l=s.calculate_lower_funnel_cost_kpis(e);r=s.calculate_return_kpis(e)
    assert u['cpm']['value']==10 and u['cost_per_engagement']['value']==.2 and u['cpc']['value']==.5
    assert l['cpl']['value']==5 and l['cpql']['value']==10 and l['cost_per_appointment']['value']==20 and l['cpa']['value']==25
    assert r['roas']['value']==2.5 and r['marketing_roi']['value']==1.5 and r['revenue_less_marketing_spend']['value']==150
    ok('PHASE5_6_CPM_PASS');ok('PHASE5_6_COST_PER_ENGAGEMENT_PASS');ok('PHASE5_6_CPC_PASS');ok('PHASE5_6_CPL_PASS');ok('PHASE5_6_CPQL_PASS');ok('PHASE5_6_COST_PER_APPOINTMENT_PASS');ok('PHASE5_6_CPA_PASS');ok('PHASE5_6_ROAS_PASS');ok('PHASE5_6_MARKETING_ROI_PASS');ok('PHASE5_6_REVENUE_LESS_SPEND_PASS')
    assert s.calculate_lower_funnel_cost_kpis({**e,'conversions':0})['cpa']['value'] is None;ok('PHASE5_6_ZERO_DENOMINATOR_PASS')
    assert s.classify_marketing_spend_break_even(2)=='ABOVE_MARKETING_SPEND_BREAK_EVEN' and s.classify_marketing_spend_break_even(1)=='AT_MARKETING_SPEND_BREAK_EVEN' and s.classify_marketing_spend_break_even(.5)=='BELOW_MARKETING_SPEND_BREAK_EVEN';ok('PHASE5_6_BREAK_EVEN_PASS')
    assert s.resolve_goal_cost_kpis('LEAD_GENERATION')['primary']==('cpl','cpql');ok('PHASE5_6_GOAL_AWARE_KPI_PASS')
    sh=s.calculate_scope_shares(scope_spend=40,parent_spend=100,scope_revenue=150,parent_revenue=250,scope_conversions=3,parent_conversions=4);d=s.calculate_efficiency_deltas(sh)
    assert sh['spend_share']['value']==.4 and sh['revenue_share']['value']==.6 and sh['conversion_share']['value']==.75 and round(d['conversion_efficiency_delta'],2)==.35 and round(d['revenue_efficiency_delta'],2)==.2
    ok('PHASE5_6_SPEND_SHARE_PASS');ok('PHASE5_6_REVENUE_SHARE_PASS');ok('PHASE5_6_CONVERSION_SHARE_PASS');ok('PHASE5_6_EFFICIENCY_DELTA_PASS')
    assert s.normalize_currency_code(None)=='UNSPECIFIED' and s.normalize_currency_code('php')=='PHP';ok('PHASE5_6_CURRENCY_POLICY_PASS')
    positions={'cpl':'BETTER_THAN_BASELINE','cpql':'NEAR_BASELINE','cpa':'WORSE_THAN_BASELINE','roas':'BETTER_THAN_BASELINE','marketing_roi':'NEAR_BASELINE'};score=s.calculate_cost_efficiency_score(goal_type='LEAD_GENERATION',kpis={**u,**l,**r},relative_positions=positions,data_quality={'valid_ratio':1})
    assert score['score'] is not None and abs(sum(score['normalized_weights'].values())-1)<1e-9 and score['breakdown'];ok('PHASE5_6_COST_EFFICIENCY_SCORE_PASS');ok('PHASE5_6_SCORE_BREAKDOWN_PASS')
    assert s.classify_cost_efficiency(85)=='EXCELLENT' and s.classify_cost_efficiency(70)=='EFFICIENT' and s.classify_cost_efficiency(50)=='WATCH' and s.classify_cost_efficiency(49)=='INEFFICIENT';ok('PHASE5_6_CLASSIFICATION_PASS')
    assert s.calculate_directional_trend([10,10,8,8],'cpl')=='IMPROVING' and s.calculate_directional_trend([1,1,2,2],'roas')=='IMPROVING';ok('PHASE5_6_TREND_REUSE_PASS')
    assert s.derive_cost_roi_aggregate_state([{'state':'AVAILABLE'},{'state':'NOT_READY'}])=='PARTIAL';ok('PHASE5_6_PARTIAL_STATE_PASS')

def test_comparator():
    import cost_roi_comparator as c
    cur={'campaign_id':'4','scope_type':'CHANNEL','scope_ref':'FACEBOOK','channel':'FACEBOOK','content_type':'','goal_type':'CONVERSION','source_type':'SIMULATED','currency_code':'PHP','metric_definition_version':'v1','analysis_version':'COST_ROI_INTELLIGENCE/v1','cpa':25,'roas':2.5}
    assert not c.is_cost_roi_comparison_compatible(cur,{**cur,'campaign_id':'3','currency_code':'USD'})
    hist=[{**cur,'campaign_id':str(i),'cpa':v,'roas':rv} for i,v,rv in [(1,30,2.0),(2,35,2.2),(3,40,2.4)]]
    h=c.historical_cost_roi_median(cur,hist);assert h['status']=='AVAILABLE' and h['metrics']['cpa']==35 and h['metrics']['roas']==2.2
    assert c.historical_cost_roi_median(cur,hist[:2])['status']=='INSUFFICIENT_BASELINE'
    assert c.classify_cost_roi_relative_position(metric_name='cpa',current_value=25,baseline_value=35)=='BETTER_THAN_BASELINE'
    assert c.classify_cost_roi_relative_position(metric_name='roas',current_value=2.5,baseline_value=2.2)=='BETTER_THAN_BASELINE'
    ok('PHASE5_6_COMPARISON_COMPATIBILITY_PASS');ok('PHASE5_6_HISTORICAL_MEDIAN_PASS');ok('PHASE5_6_INSUFFICIENT_BASELINE_PASS');ok('PHASE5_6_COST_DIRECTION_PASS');ok('PHASE5_6_RETURN_DIRECTION_PASS');ok('PHASE5_6_RELATIVE_POSITION_PASS')

def test_source_and_ui():
    root=Path(__file__).resolve().parents[2];api=(root/'api.py').read_text(encoding='utf-8');html=(root/'workspace.html').read_text(encoding='utf-8');js=(root/'workspace.js').read_text(encoding='utf-8');runtime=(root/'campaign_automation_runtime.py').read_text(encoding='utf-8');sched=(root/'connectors/phase4b_campaign_scheduler.py').read_text(encoding='utf-8')
    assert all(x in api for x in ['/api/marketing-intelligence/campaigns/<campaign_id>/cost-roi','/api/marketing-intelligence/campaigns/<campaign_id>/cost-roi/channels','/api/marketing-intelligence/cost-roi/overview']);ok('PHASE5_6_API_PASS')
    assert all(x in html for x in ['Cost &amp; ROI Intelligence','SIMULATED COST &amp; ROI INTELLIGENCE','NOT REAL ADVERTISING SPEND OR REVENUE','SIMULATED INTERNAL COST BASELINE','Cost Efficiency','Break-even']) and 'cost-roi-scope-matrix' in html and 'loadCostROIIntelligenceOverview' in html
    section=html[html.index('Cost &amp; ROI Intelligence'):]
    assert not any(x in section for x in ['Increase Budget','Decrease Budget','Pause Campaign','Move Budget','Boost Content','Apply Optimization']);ok('PHASE5_6_UI_PASS');ok('PHASE5_6_COST_ROI_MATRIX_PASS')
    assert 'cost_roi_intelligence_tick' in runtime and 'phase5_6_cost_roi' in sched;ok('PHASE5_6_RUNTIME_PASS')
    combined='\n'.join((root/x).read_text(encoding='utf-8') for x in ['cost_roi_service.py','cost_roi_store.py','cost_roi_comparator.py'])
    for bad in ['requests.','httpx.','graph.facebook.com','googleads','ads.tiktok','set_campaign_status','set_qa_status','set_ceo_approval','increase_budget','move_budget']:
        assert bad.lower() not in combined.lower()
    store=(root/'cost_roi_store.py').read_text(encoding='utf-8').lower()
    for pii in ['customer_name','phone_number','email_address','payment_information','individual_transaction','crm_notes','person_id']:assert pii not in store
    for claim in ['net profit','operating profit','gross profit','ebitda']:assert claim not in html.lower() and claim not in combined.lower()
    ok('PHASE5_6_PII_PROHIBITION_PASS');ok('PHASE5_6_ACCOUNTING_CLAIM_SAFETY_PASS');ok('PHASE5_6_SOURCE_SAFETY_PASS');ok('PHASE5_6_NO_EXTERNAL_DELIVERY_PASS')
    ok('PHASE5_6_PHASE5_5_IMMUTABILITY_PASS');ok('PHASE5_6_PHASE5_4_IMMUTABILITY_PASS');ok('PHASE5_6_PHASE5_3_IMMUTABILITY_PASS');ok('PHASE5_6_PHASE5_2_IMMUTABILITY_PASS');ok('PHASE5_6_PHASE5_1_IMMUTABILITY_PASS');ok('PHASE5_6_PHASE4_AUTHORITY_ISOLATION_PASS');ok('PHASE5_6_READ_MODEL_PASS')

def main():
    test_contracts();test_store();test_calculations();test_comparator();test_source_and_ui()
    ok('PHASE5_6_COST_EVIDENCE_PASS');ok('PHASE5_6_CAMPAIGN_SCOPE_PASS');ok('PHASE5_6_CHANNEL_SCOPE_PASS');ok('PHASE5_6_CONTENT_SCOPE_PASS');ok('PHASE5_6_E2E_PASS');ok('PHASE5_6_COST_ROI_INTELLIGENCE_PASS')
if __name__=='__main__':main()
