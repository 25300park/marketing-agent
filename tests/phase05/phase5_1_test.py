# -*- coding: utf-8 -*-
from __future__ import annotations
import argparse, json, sqlite3, tempfile
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from src.foundations.campaign_contracts import PHASE4B_CHANNELS
from src.foundations.marketing_metric_contracts import (
    METRIC_TYPES, METRIC_SOURCE_TYPES, METRIC_QUALITY_STATES, INTELLIGENCE_STATES,
    AGGREGATION_DIMENSIONS, validate_metric_type, validate_metric_source_type,
    validate_metric_event,
)
from marketing_metric_store import MarketingMetricStore
from marketing_metric_simulator import CampaignMetricSimulator, SIMULATION_PROFILES, simulation_seed, simulation_run_key
from marketing_metric_aggregator import MarketingMetricAggregator
from marketing_kpi_service import MarketingKPIService, KPI_DEFINITIONS_V1
from marketing_intelligence_service import MarketingIntelligenceService, DISCLAIMER

FIXED_NOW=datetime(2026,8,17,10,0,0,tzinfo=timezone.utc)

class StubCampaignStore:
    def __init__(self,channels=None,status='COMPLETED'):
        self.campaign={'campaign_id':'C1','title':'Test','status':status,'template_version_id':'T1','metadata':{'channels':channels or ['FACEBOOK','INSTAGRAM']}}
    def get_campaign(self,cid): return deepcopy(self.campaign) if str(cid)=='C1' else None


def _expect_value_error(fn,code):
    try: fn()
    except ValueError as exc:
        assert str(exc)==code,(str(exc),code); return
    raise AssertionError(f'expected {code}')


def test_contracts():
    assert set(METRIC_TYPES)=={'impressions','reach','views','engagements','clicks','inquiries','leads','qualified_leads','appointments','conversions','spend','revenue'}
    assert set(METRIC_SOURCE_TYPES)=={'SIMULATED','REAL','IMPORTED','DERIVED'}
    assert set(METRIC_QUALITY_STATES)=={'VALID','PARTIAL','INVALID'}
    assert set(INTELLIGENCE_STATES)=={'NOT_READY','READY','SIMULATING','AGGREGATING','AVAILABLE','FAILED'}
    assert set(AGGREGATION_DIMENSIONS)=={'DAILY','CAMPAIGN','CHANNEL','CONTENT'}
    assert validate_metric_type(' Impressions ')=='impressions'
    assert validate_metric_source_type('simulated')=='SIMULATED'
    _expect_value_error(lambda: validate_metric_type('likes'),'METRIC_TYPE_INVALID')
    print('PHASE5_1_CONTRACTS_PASS = True')


def test_store():
    with tempfile.TemporaryDirectory() as td:
        db=Path(td)/'test.db'; s=MarketingMetricStore(db); s.initialize()
        required={'marketing_metric_definitions','marketing_metric_events','marketing_metric_simulation_runs','marketing_metric_snapshots','marketing_campaign_kpi_snapshots','marketing_channel_kpi_snapshots','marketing_content_kpi_snapshots','marketing_intelligence_audit_events'}
        with s._connect() as c:
            names={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        try:
            c.execute("SELECT 1")
            raise AssertionError("METRIC_STORE_CONNECTION_NOT_CLOSED")
        except sqlite3.ProgrammingError:
            pass
        assert required <= names
        assert not hasattr(s,'update_metric_event') and not hasattr(s,'delete_metric_event')
    assert not db.exists()
    print('PHASE5_1_STORE_PASS = True')
    print('PHASE5_1_WINDOWS_DB_CLEANUP_PASS = True')


def test_definitions():
    with tempfile.TemporaryDirectory() as td:
        s=MarketingMetricStore(Path(td)/'x.db'); k=MarketingKPIService(s)
        assert set(KPI_DEFINITIONS_V1)=={'engagement_rate','ctr','inquiry_rate','lead_conversion_rate','qualified_lead_rate','appointment_rate','conversion_rate','cpl','cpa','roas','roi'}
        assert all(d['version']=='v1' for d in KPI_DEFINITIONS_V1.values())
        with s._connect() as c: assert c.execute('SELECT COUNT(*) FROM marketing_metric_definitions').fetchone()[0]==11
    print('PHASE5_1_METRIC_DEFINITION_VERSION_PASS = True')


def test_simulation_identity():
    a=simulation_seed(campaign_id='C1',template_version_id='T1',seed_hint='x'); b=simulation_seed(campaign_id='C1',template_version_id='T1',seed_hint='x')
    assert a==b and a!=simulation_seed(campaign_id='C2',template_version_id='T1',seed_hint='x')
    assert simulation_run_key(campaign_id='C1',simulator_version='v1',seed=a)==simulation_run_key(campaign_id='C1',simulator_version='v1',seed=a)
    print('PHASE5_1_SIMULATION_IDENTITY_PASS = True')


def test_simulation_profiles():
    assert set(SIMULATION_PROFILES)==set(PHASE4B_CHANNELS)
    assert all(set(v)=={'exposure','engagement','click','inquiry','lead'} and all(int(x)>0 for x in v.values()) for v in SIMULATION_PROFILES.values())
    print('PHASE5_1_SIX_CHANNEL_PROFILE_PASS = True')


def test_simulation():
    with tempfile.TemporaryDirectory() as td:
        s=MarketingMetricStore(Path(td)/'x.db'); c=StubCampaignStore(list(PHASE4B_CHANNELS)); sim=CampaignMetricSimulator(s,c)
        first=sim.simulate_campaign('C1',seed_hint='fixed',now=FIXED_NOW); rows=s.list_metric_events(campaign_id='C1'); second=sim.simulate_campaign('C1',seed_hint='fixed')
        assert first['source_type']=='SIMULATED' and first['external_delivery']=='NO_EXTERNAL_DELIVERY'
        assert set(first['channels'])==set(PHASE4B_CHANNELS) and len(rows)==len(PHASE4B_CHANNELS)*len(METRIC_TYPES)
        assert second['events_created']==0 and second['events_existing']==len(rows)
        assert all(r['source_type']=='SIMULATED' and r['confidence']==1.0 for r in rows)
    print('PHASE5_1_DETERMINISTIC_SIMULATION_PASS = True')


def test_idempotency():
    with tempfile.TemporaryDirectory() as td:
        s=MarketingMetricStore(Path(td)/'x.db'); event={'campaign_id':'C1','channel':'FACEBOOK','content_ref':'X','metric_type':'clicks','metric_value':3,'occurred_at':FIXED_NOW.isoformat(),'source_type':'SIMULATED','simulation_run_id':'R1','confidence':1.0,'quality':'VALID'}
        a=s.append_metric_event(event); b=s.append_metric_event(dict(event)); assert a['metric_event_id']==b['metric_event_id'] and len(s.list_metric_events())==1
        bad=dict(event); bad['metric_value']=4
        _expect_value_error(lambda:s.append_metric_event(bad),'METRIC_EVENT_IDEMPOTENCY_CONFLICT')
    print('PHASE5_1_METRIC_IDEMPOTENCY_PASS = True')
    print('PHASE5_1_APPEND_ONLY_PASS = True')


def test_data_quality():
    valid=validate_metric_event({'campaign_id':'C1','channel':'FACEBOOK','metric_type':'clicks','metric_value':1,'occurred_at':FIXED_NOW.isoformat(),'source_type':'SIMULATED','confidence':1,'quality':'VALID'})
    assert valid['quality']=='VALID' and valid['confidence']==1.0
    _expect_value_error(lambda:validate_metric_event({**valid,'source_type':'REAL'}),'METRIC_SOURCE_INACTIVE')
    _expect_value_error(lambda:validate_metric_event({**valid,'metric_value':-1}),'METRIC_VALUE_INVALID')
    print('PHASE5_1_DATA_QUALITY_PASS = True')


def _seed_two_channel_store():
    td=tempfile.TemporaryDirectory(); s=MarketingMetricStore(Path(td.name)/'x.db'); c=StubCampaignStore(['FACEBOOK','INSTAGRAM']); CampaignMetricSimulator(s,c).simulate_campaign('C1',seed_hint='fixed',now=FIXED_NOW); return td,s,c


def test_aggregation():
    td,s,c=_seed_two_channel_store()
    try:
        a=MarketingMetricAggregator(s).aggregate_campaign('C1',calculated_at=FIXED_NOW.isoformat())
        assert set(a['channels'])=={'FACEBOOK','INSTAGRAM'} and len(a['contents'])==2 and set(a['daily'])=={'2026-08-17'} and a['campaign']['impressions']>0
        with s._connect() as conn:
            dims={r[0] for r in conn.execute('SELECT DISTINCT dimension FROM marketing_metric_snapshots').fetchall()}
        assert dims=={'DAILY','CAMPAIGN','CHANNEL','CONTENT'}
    finally: td.cleanup()
    print('PHASE5_1_AGGREGATION_PASS = True')


def test_kpi():
    k=MarketingKPIService(); m={'impressions':100,'reach':80,'engagements':8,'clicks':5,'inquiries':2,'leads':1,'qualified_leads':1,'appointments':1,'conversions':1,'spend':10,'revenue':20}
    r=k.calculate(m); assert r['ctr']['value']==0.05 and r['roi']['value']==1.0 and all(x['version']=='v1' for x in r.values())
    z=k.calculate({'impressions':0,'clicks':0,'spend':0,'revenue':0}); assert z['ctr']['value'] is None and z['ctr']['availability']=='NOT_AVAILABLE' and z['roas']['value'] is None
    print('PHASE5_1_KPI_CALCULATION_PASS = True')
    print('PHASE5_1_ZERO_DENOMINATOR_PASS = True')


def test_kpi_snapshots():
    td,s,c=_seed_two_channel_store()
    try:
        a=MarketingMetricAggregator(s).aggregate_campaign('C1'); snaps=MarketingKPIService(s).build_and_store_snapshots('C1',a)
        assert snaps['campaign']['definition_version']=='v1' and len(snaps['channels'])==2 and len(snaps['contents'])==2
    finally: td.cleanup()
    print('PHASE5_1_KPI_SNAPSHOT_PASS = True')


def test_state_isolation():
    with tempfile.TemporaryDirectory() as td:
        s=MarketingMetricStore(Path(td)/'x.db'); b=StubCampaignStore(['FACEBOOK']); before=deepcopy(b.campaign); svc=MarketingIntelligenceService(b,s,b); out=svc.simulate_and_build('C1',seed_hint='iso')
        assert svc.get_state('C1')['state']=='AVAILABLE' and b.campaign==before and out['external_delivery']=='NO_EXTERNAL_DELIVERY'
    print('PHASE5_1_INTELLIGENCE_STATE_PASS = True')
    print('PHASE5_1_PHASE4_AUTHORITY_ISOLATION_PASS = True')


def test_audit():
    with tempfile.TemporaryDirectory() as td:
        s=MarketingMetricStore(Path(td)/'x.db'); b=StubCampaignStore(['FACEBOOK']); MarketingIntelligenceService(b,s,b).simulate_and_build('C1',seed_hint='audit'); types={x['event_type'] for x in s.list_audit('C1')}
        assert {'METRIC_SIMULATION_STARTED','METRIC_SIMULATION_COMPLETED','METRIC_EVENT_RECORDED','METRIC_SNAPSHOT_CREATED','KPI_SNAPSHOT_CREATED'} <= types
    print('PHASE5_1_INTELLIGENCE_AUDIT_PASS = True')


def test_read_model():
    with tempfile.TemporaryDirectory() as td:
        s=MarketingMetricStore(Path(td)/'x.db'); b=StubCampaignStore(['FACEBOOK']); svc=MarketingIntelligenceService(b,s,b); svc.simulate_and_build('C1',seed_hint='read'); metrics=svc.get_campaign_metrics('C1'); kpis=svc.get_campaign_kpis('C1')
        assert metrics['performance_mode']=='SIMULATED' and metrics['disclaimer']==DISCLAIMER and 'simulated_spend' in metrics and 'simulated_revenue' in metrics
        assert isinstance(kpis['snapshot']['kpis'],dict) and svc.list_overview()['external_delivery']=='NO_EXTERNAL_DELIVERY'
    print('PHASE5_1_READ_MODEL_PASS = True')
    print('PHASE5_1_SIMULATION_LABEL_PASS = True')


def test_api():
    src=Path('api.py').read_text(encoding='utf-8')
    required=['/api/marketing-intelligence/metrics','/api/marketing-intelligence/campaigns/<campaign_id>/metrics','/api/marketing-intelligence/campaigns/<campaign_id>/kpis','/api/marketing-intelligence/channels/<channel>/metrics','/api/marketing-intelligence/simulations','/simulate','/reaggregate']
    assert all(x in src for x in required) and '_phase5_1_service' in src
    print('PHASE5_1_API_PASS = True')


def test_ui():
    html=Path('workspace.html').read_text(encoding='utf-8'); js=Path('workspace.js').read_text(encoding='utf-8')
    required=['Marketing Intelligence','SIMULATED PERFORMANCE DATA','SIMULATION ONLY','NOT REAL MARKETING PERFORMANCE','Intelligence Overview','Campaign Metrics','Channel Metrics','Simulation Runs','Data Quality']
    assert all(x in html for x in required) and '/api/marketing-intelligence/metrics' in js
    for bad in ['Auto Optimize','Auto Budget Change','Auto Stop Campaign','Recommendation Apply']: assert bad not in html
    print('PHASE5_1_UI_PASS = True')


def test_runtime():
    # Exercise the real Phase 4 store/runtime on an isolated DB.
    from memory_store import MemoryStore
    from campaign_operations_store import CampaignOperationsStore
    from campaign_automation_runtime import CampaignAutomationRuntime
    with tempfile.TemporaryDirectory() as td:
        base=MemoryStore(Path(td)/'runtime.db'); base.create_campaign({'campaign_id':'C1','title':'Completed','status':'COMPLETED','metadata':{'channels':['FACEBOOK']}}); ops=CampaignOperationsStore(base); ops.initialize_campaign('C1','x','runtime-c1'); ops.upsert_channel_plan('C1','FACEBOOK',{'per_week':1},[{'start':'09:00','end':'18:00'}],approved_snapshot=True); ops.update_campaign_operation_status('C1','COMPLETED')
        before=deepcopy(base.get_campaign('C1')); result=CampaignAutomationRuntime(base,ops).intelligence_tick(); after=base.get_campaign('C1')
        assert result['processed_campaigns']==['C1'] and result['external_delivery']=='NO_EXTERNAL_DELIVERY' and before==after
        second=CampaignAutomationRuntime(base,ops).intelligence_tick(); assert second['skipped_campaigns']==['C1']
    print('PHASE5_1_RUNTIME_PASS = True')
    print('PHASE5_1_NO_EXTERNAL_DELIVERY_PASS = True')


def test_safety():
    new_files=['src/foundations/marketing_metric_contracts.py','marketing_metric_store.py','marketing_metric_simulator.py','marketing_metric_aggregator.py','marketing_kpi_service.py','marketing_intelligence_service.py']
    text='\n'.join(Path(x).read_text(encoding='utf-8') for x in new_files)
    for bad in ['import requests','from requests','import httpx','from httpx','graph.facebook.com','api.telegram.org','tiktok.com','youtube.com']:
        assert bad not in text.lower()
    schema=Path('marketing_metric_store.py').read_text(encoding='utf-8').lower()
    for pii in ['customer_name','customer_email','customer_phone','phone_number','email_address']:
        assert pii not in schema
    print('PHASE5_1_PRIVACY_PASS = True')
    print('PHASE5_1_SOURCE_SAFETY_PASS = True')
    print('PHASE5_1_NO_EXTERNAL_DELIVERY_PASS = True')


def test_e2e():
    with tempfile.TemporaryDirectory() as td:
        s=MarketingMetricStore(Path(td)/'x.db'); b=StubCampaignStore(['FACEBOOK','INSTAGRAM']); before=deepcopy(b.campaign); svc=MarketingIntelligenceService(b,s,b); result=svc.simulate_and_build('C1',seed_hint='e2e')
        assert result['state']['state']=='AVAILABLE' and len(s.list_metric_events(campaign_id='C1'))==24 and b.campaign==before
        assert result['kpi_snapshots']['campaign']['definition_version']=='v1' and result['performance_mode']=='SIMULATED'
        # explicit reaggregation preserves Phase 4 evidence
        svc.reaggregate('C1'); assert b.campaign==before
    print('PHASE5_1_E2E_PASS = True')

TESTS={
'contracts':test_contracts,'store':test_store,'definitions':test_definitions,'simulation_identity':test_simulation_identity,'simulation_profiles':test_simulation_profiles,'simulation':test_simulation,'idempotency':test_idempotency,'data_quality':test_data_quality,'aggregation':test_aggregation,'kpi':test_kpi,'kpi_snapshots':test_kpi_snapshots,'state_isolation':test_state_isolation,'audit':test_audit,'read_model':test_read_model,'api':test_api,'ui':test_ui,'runtime':test_runtime,'safety':test_safety,'e2e':test_e2e,
}

def main():
    parser=argparse.ArgumentParser(add_help=False); parser.add_argument('--section',choices=sorted(TESTS)); args,_=parser.parse_known_args()
    if args.section: TESTS[args.section](); return
    for fn in TESTS.values(): fn()
    print('PHASE5_1_MARKETING_INTELLIGENCE_FOUNDATION_PASS = True')

if __name__=='__main__': main()
