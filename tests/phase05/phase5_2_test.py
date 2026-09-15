# -*- coding: utf-8 -*-
from __future__ import annotations
import argparse, json, sqlite3, tempfile
from copy import deepcopy
from pathlib import Path
from src.foundations.campaign_performance_contracts import *
from campaign_performance_service import resolve_goal_type,resolve_goal_target,resolve_goal_kpis,calculate_goal_progress,calculate_performance_score,classify_performance,calculate_trend
from campaign_performance_store import CampaignPerformanceStore
from campaign_performance_comparator import is_comparison_compatible,compare_previous_campaign,historical_median_baseline
from marketing_metric_store import MarketingMetricStore
from marketing_intelligence_service import MarketingIntelligenceService
from campaign_performance_service import CampaignPerformanceService

def _expect_error(fn,code):
    try: fn()
    except ValueError as exc: assert str(exc)==code; return
    raise AssertionError(code)

def test_contracts():
    assert set(CAMPAIGN_GOAL_TYPES)=={'AWARENESS','ENGAGEMENT','TRAFFIC','LEAD_GENERATION','CONVERSION'}
    assert set(PERFORMANCE_CLASSIFICATIONS)=={'EXCEEDING','ON_TRACK','WATCH','UNDERPERFORMING','INSUFFICIENT_DATA'}
    assert set(PERFORMANCE_TRENDS)=={'IMPROVING','STABLE','DECLINING','INSUFFICIENT_DATA'}
    assert GOAL_KPI_MAPPING['LEAD_GENERATION']['primary']=='leads'
    assert validate_goal_type('traffic')=='TRAFFIC'
    _expect_error(lambda:validate_goal_type('ROI'),'CAMPAIGN_GOAL_TYPE_INVALID')
    print('PHASE5_2_CONTRACTS_PASS = True')

def test_goal_resolution():
    c={'goal_type':'AWARENESS','template_title':'Brand Awareness'}; b={'goal_type':'LEAD_GENERATION','target_leads':20}
    assert resolve_goal_type(c,b)=='LEAD_GENERATION'
    t=resolve_goal_target('LEAD_GENERATION',b); assert t['status']=='DEFINED' and t['target']==20
    assert resolve_goal_target('CONVERSION',{})['status']=='TARGET_NOT_DEFINED'
    print('PHASE5_2_GOAL_RESOLUTION_PASS = True')

def test_goal_kpis():
    snap={'kpis':{'leads':{'value':12,'availability':'AVAILABLE'},'inquiry_rate':{'value':.3,'availability':'AVAILABLE'},'cpl':{'value':10,'availability':'AVAILABLE'}}}
    r=resolve_goal_kpis('LEAD_GENERATION',snap); assert r['primary']['name']=='leads' and r['primary']['value']==12 and len(r['secondary'])==2
    print('PHASE5_2_GOAL_KPI_MAPPING_PASS = True')

def test_goal_progress():
    assert calculate_goal_progress(actual=12,target=20)=={'value':.6,'status':'AVAILABLE'}
    assert calculate_goal_progress(actual=12,target=None)['status']=='TARGET_NOT_DEFINED'
    print('PHASE5_2_GOAL_PROGRESS_PASS = True')

def test_score():
    r=calculate_performance_score(primary_component={'score':80},secondary_components=[{'score':60},{'score':80}],goal_progress={'status':'AVAILABLE','value':.75},data_quality={'valid_ratio':1})
    assert 0<=r['score']<=100 and set(r['breakdown'])=={'primary','secondary','goal','quality'}
    r2=calculate_performance_score(primary_component={'score':80},secondary_components=[],goal_progress={'status':'TARGET_NOT_DEFINED','value':None},data_quality={'valid_ratio':1})
    assert abs(sum(r2['normalized_weights'].values())-1)<1e-9 and set(r2['normalized_weights'])=={'primary','quality'}
    print('PHASE5_2_PERFORMANCE_SCORE_PASS = True'); print('PHASE5_2_SCORE_BREAKDOWN_PASS = True')

def test_classification():
    assert classify_performance(90)=='EXCEEDING'; assert classify_performance(70)=='ON_TRACK'; assert classify_performance(50)=='WATCH'; assert classify_performance(49.999)=='UNDERPERFORMING'; assert classify_performance(99,sufficient_data=False)=='INSUFFICIENT_DATA'
    print('PHASE5_2_CLASSIFICATION_PASS = True')

def test_trend():
    assert calculate_trend([1,1,2,2])=='IMPROVING'; assert calculate_trend([2,2,1,1])=='DECLINING'; assert calculate_trend([1,1,1.01,1.01])=='STABLE'; assert calculate_trend([1,2,3])=='INSUFFICIENT_DATA'
    print('PHASE5_2_TREND_PASS = True')



def _snap(cid='C1',goal='LEAD_GENERATION',value=10,source='SIMULATED',version='v1',analysis='CAMPAIGN_PERFORMANCE/v1',template='T:v1',at='2026-08-18T00:00:00+00:00'):
    return {'campaign_id':cid,'goal_type':goal,'primary_kpi':'leads','primary_kpi_value':value,'source_type':source,'metric_definition_version':version,'analysis_version':analysis,'template_version_id':template,'calculated_at':at,'snapshot_id':cid+'-S'}

def test_store():
    with tempfile.TemporaryDirectory() as td:
        db=Path(td)/'p.db'; store=CampaignPerformanceStore(db); store.initialize()
        with store._connect() as conn:
            names={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert {'campaign_performance_state','campaign_performance_snapshots','campaign_performance_comparisons','campaign_performance_audit_events'}<=names
        conn=store._connect()
        with conn: conn.execute('SELECT 1').fetchone()
        try: conn.execute('SELECT 1'); raise AssertionError('CONNECTION_NOT_CLOSED')
        except sqlite3.ProgrammingError: pass
    assert not db.exists()
    print('PHASE5_2_STORE_PASS = True'); print('PHASE5_2_WINDOWS_DB_CLEANUP_PASS = True')

def test_comparison_compatibility():
    a=_snap(); assert is_comparison_compatible(a,_snap(cid='C2'))
    assert not is_comparison_compatible(a,_snap(cid='C2',source='REAL'))
    assert not is_comparison_compatible(a,_snap(cid='C2',version='v2'))
    print('PHASE5_2_COMPARISON_COMPATIBILITY_PASS = True')

def test_previous():
    c=_snap(value=12,at='2026-08-18'); h=[_snap(cid='C0',value=8,at='2026-08-10'),_snap(cid='C2',value=10,at='2026-08-17')]
    r=compare_previous_campaign(c,h); assert r['status']=='AVAILABLE' and r['baseline_campaign_id']=='C2' and r['comparison_delta']==2
    assert compare_previous_campaign(c,[])['status']=='INSUFFICIENT_BASELINE'
    print('PHASE5_2_PREVIOUS_CAMPAIGN_COMPARISON_PASS = True')

def test_historical():
    c=_snap(value=12); h=[_snap(cid='A',value=8),_snap(cid='B',value=10),_snap(cid='D',value=14)]
    r=historical_median_baseline(c,h,comparison_type='SAME_GOAL'); assert r['baseline_value']==10 and r['sample_size']==3
    assert historical_median_baseline(c,h[:2],comparison_type='SAME_GOAL')['status']=='INSUFFICIENT_BASELINE'
    rt=historical_median_baseline(c,h,comparison_type='SAME_TEMPLATE'); assert rt['status']=='AVAILABLE'
    print('PHASE5_2_HISTORICAL_MEDIAN_PASS = True'); print('PHASE5_2_INSUFFICIENT_BASELINE_PASS = True')



class PerfStub:
    def __init__(self,cid='C1',goal='LEAD_GENERATION',target=4):
        self.campaign={'campaign_id':cid,'title':'Perf','status':'COMPLETED','template_version_id':'T:v1','metadata':{'channels':['FACEBOOK','INSTAGRAM'],'goal_type':goal,'brief':{'goal_type':goal,'target_leads':target}}}
    def get_campaign(self,cid): return deepcopy(self.campaign) if str(cid)==str(self.campaign['campaign_id']) else None

def _prepared_service(td,cid='C1',target=4):
    db=Path(td)/'all.db'; base=PerfStub(cid,target=target); metrics=MarketingMetricStore(db); MarketingIntelligenceService(base,metrics,base).simulate_and_build(cid,seed_hint='perf')
    perf=CampaignPerformanceStore(db); svc=CampaignPerformanceService(base,metrics,perf,base); return base,metrics,perf,svc

def test_snapshot_state_audit():
    with tempfile.TemporaryDirectory() as td:
        base,metrics,perf,svc=_prepared_service(td); before=deepcopy(base.campaign); first=svc.analyze_campaign('C1'); second=svc.reanalyze_campaign('C1')
        rows=perf.list_snapshots('C1'); assert len(rows)==2 and rows[0]['snapshot_id']!=rows[1]['snapshot_id']
        assert all(r['analysis_version']=='CAMPAIGN_PERFORMANCE/v1' for r in rows)
        assert first['state']['state']=='AVAILABLE' and base.campaign==before and metrics.get_state('C1')['state']=='AVAILABLE'
        types=[x['event_type'] for x in perf.list_audit('C1')]
        assert 'CAMPAIGN_ANALYSIS_STARTED' in types and 'PERFORMANCE_SNAPSHOT_CREATED' in types and 'CAMPAIGN_ANALYSIS_COMPLETED' in types
    print('PHASE5_2_SNAPSHOT_PASS = True'); print('PHASE5_2_APPEND_ONLY_PASS = True'); print('PHASE5_2_ANALYSIS_VERSION_PASS = True')
    print('PHASE5_2_ANALYSIS_STATE_PASS = True'); print('PHASE5_2_PHASE5_1_IMMUTABILITY_PASS = True'); print('PHASE5_2_PHASE4_AUTHORITY_ISOLATION_PASS = True'); print('PHASE5_2_PERFORMANCE_AUDIT_PASS = True')

def test_read_model():
    with tempfile.TemporaryDirectory() as td:
        _,_,_,svc=_prepared_service(td); svc.analyze_campaign('C1'); p=svc.get_campaign_performance('C1'); t=svc.get_campaign_trend('C1'); c=svc.get_campaign_comparison('C1'); o=svc.get_performance_overview()
        assert p['performance_mode']=='SIMULATED' and p['disclaimer']=='NOT REAL MARKETING PERFORMANCE' and p['snapshot']['score_breakdown']
        assert t['trend'] in PERFORMANCE_TRENDS and c['baseline_label']=='SIMULATED INTERNAL BASELINE' and o['total_analyzed_campaigns']==1
    print('PHASE5_2_READ_MODEL_PASS = True')



def test_api():
    src=Path('api.py').read_text(encoding='utf-8')
    required=['/api/marketing-intelligence/campaigns/<campaign_id>/performance','/api/marketing-intelligence/campaigns/<campaign_id>/trend','/api/marketing-intelligence/campaigns/<campaign_id>/comparison','/api/marketing-intelligence/performance/overview','/analyze','/reanalyze']
    assert all(x in src for x in required) and '_phase5_2_service' in src and 'CampaignPerformanceService' in src
    print('PHASE5_2_API_PASS = True')

def test_ui():
    html=Path('workspace.html').read_text(encoding='utf-8'); js=Path('workspace.js').read_text(encoding='utf-8')
    required=['Campaign Performance','Performance Score','Goal Progress','Primary KPI','Secondary KPI','Trend','Previous Campaign Comparison','Same Goal Baseline','Data Quality','Why this score?','SIMULATED PERFORMANCE ANALYSIS','NOT REAL MARKETING PERFORMANCE','SIMULATED INTERNAL BASELINE']
    assert all(x in html for x in required) and '/api/marketing-intelligence/performance/overview' in js
    for bad in ['Auto Optimize','Change Budget','Increase Posting','Remove Channel','Apply Optimization']:
        assert bad not in html
    print('PHASE5_2_UI_PASS = True')

def test_runtime():
    from memory_store import MemoryStore
    from campaign_operations_store import CampaignOperationsStore
    from campaign_automation_runtime import CampaignAutomationRuntime
    with tempfile.TemporaryDirectory() as td:
        base=MemoryStore(Path(td)/'runtime.db')
        base.create_campaign({'campaign_id':'C1','title':'Completed','status':'COMPLETED','objective':'Generate leads','metadata':{'channels':['FACEBOOK'],'goal_type':'LEAD_GENERATION','brief':{'goal_type':'LEAD_GENERATION','target_leads':3}}})
        ops=CampaignOperationsStore(base); ops.initialize_campaign('C1','x','runtime-p52'); ops.upsert_channel_plan('C1','FACEBOOK',{'per_week':1},[{'start':'09:00','end':'18:00'}],approved_snapshot=True); ops.update_campaign_operation_status('C1','COMPLETED')
        runtime=CampaignAutomationRuntime(base,ops); before=deepcopy(base.get_campaign('C1')); intel=runtime.intelligence_tick(); perf=runtime.performance_tick(); after=base.get_campaign('C1')
        assert intel['processed_campaigns']==['C1'] and perf['processed_campaigns']==['C1'] and before==after
        second=runtime.performance_tick(); assert second['skipped_campaigns']==['C1']
    print('PHASE5_2_RUNTIME_PASS = True'); print('PHASE5_2_NO_EXTERNAL_DELIVERY_PASS = True')

def test_safety():
    files=['src/foundations/campaign_performance_contracts.py','campaign_performance_store.py','campaign_performance_service.py','campaign_performance_comparator.py']
    text='\n'.join(Path(x).read_text(encoding='utf-8') for x in files).lower()
    for bad in ['import requests','from requests','import httpx','from httpx','graph.facebook.com','api.telegram.org','tiktok.com','youtube.com']:
        assert bad not in text
    schema=Path('campaign_performance_store.py').read_text(encoding='utf-8').lower()
    for pii in ['customer_name','customer_email','customer_phone','phone_number','email_address']:
        assert pii not in schema
    print('PHASE5_2_PRIVACY_PASS = True'); print('PHASE5_2_SOURCE_SAFETY_PASS = True'); print('PHASE5_2_NO_EXTERNAL_DELIVERY_PASS = True')

def test_e2e():
    with tempfile.TemporaryDirectory() as td:
        base,metrics,perf,svc=_prepared_service(td,target=4); before=deepcopy(base.campaign); result=svc.analyze_campaign('C1')
        snap=result['snapshot']; assert result['state']['state']=='AVAILABLE' and snap['goal_type']=='LEAD_GENERATION' and snap['primary_kpi']=='leads'
        assert snap['primary_kpi_value'] is not None and snap['analysis_version']=='CAMPAIGN_PERFORMANCE/v1' and base.campaign==before and metrics.get_state('C1')['state']=='AVAILABLE'
        assert svc.get_campaign_comparison('C1')['baseline_label']=='SIMULATED INTERNAL BASELINE'
    print('PHASE5_2_E2E_PASS = True')

TESTS={'api':test_api,'ui':test_ui,'runtime':test_runtime,'safety':test_safety,'e2e':test_e2e,'snapshot_state_audit':test_snapshot_state_audit,'read_model':test_read_model,'store':test_store,'comparison_compatibility':test_comparison_compatibility,'previous':test_previous,'historical':test_historical,'contracts':test_contracts,'goal_resolution':test_goal_resolution,'goal_kpis':test_goal_kpis,'goal_progress':test_goal_progress,'score':test_score,'classification':test_classification,'trend':test_trend}
def main():
    p=argparse.ArgumentParser(add_help=False); p.add_argument('--section',choices=sorted(TESTS)); a,_=p.parse_known_args()
    if a.section: TESTS[a.section](); return
    for fn in TESTS.values(): fn()
    print('PHASE5_2_CAMPAIGN_PERFORMANCE_ANALYTICS_PASS = True')
if __name__=='__main__': main()
