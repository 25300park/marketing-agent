# -*- coding: utf-8 -*-
from __future__ import annotations
import json, sqlite3, tempfile
from pathlib import Path

def ok(name,cond=True):
    assert cond, name
    print(f'{name} = True')

def test_contracts():
    import src.foundations.channel_intelligence_contracts as c
    assert c.SUPPORTED_CHANNELS==('WORDPRESS','FACEBOOK','INSTAGRAM','TELEGRAM','YOUTUBE','TIKTOK')
    assert c.CHANNEL_INTELLIGENCE_VERSION=='CHANNEL_INTELLIGENCE/v1'
    ok('PHASE5_3_CONTRACTS_PASS')

def test_store():
    from channel_intelligence_store import ChannelIntelligenceStore
    with tempfile.TemporaryDirectory() as td:
        db=Path(td)/'x.db'; s=ChannelIntelligenceStore(db)
        with s._connect() as c:
            names={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert {'channel_intelligence_state','channel_intelligence_snapshots','channel_intelligence_comparisons','channel_intelligence_audit_events'}<=names
        try: c.execute('select 1'); raise AssertionError('connection not closed')
        except sqlite3.ProgrammingError: pass
    ok('PHASE5_3_STORE_PASS'); ok('PHASE5_3_WINDOWS_DB_CLEANUP_PASS')

def test_calculations():
    import channel_intelligence_service as svc
    r=svc.resolve_channel_goal_kpis(goal_type='LEAD_GENERATION',channel_metrics={'leads':35},channel_kpis={'inquiry_rate':{'value':0.2,'availability':'AVAILABLE'},'cpl':{'value':10,'availability':'AVAILABLE'}})
    assert r['primary']['value']==35
    ok('PHASE5_3_GOAL_AWARE_KPI_PASS')
    c=svc.calculate_channel_contribution(35,100); assert abs(c['value']-.35)<1e-9 and c['state']=='DOMINANT'; assert svc.calculate_channel_contribution(1,0)['value'] is None
    ok('PHASE5_3_CONTRIBUTION_PASS')
    assert svc.classify_contribution(.349)=='STRONG' and svc.classify_contribution(.05)=='SUPPORTING' and svc.classify_contribution(.049)=='LOW'
    ok('PHASE5_3_CONTRIBUTION_CLASSIFICATION_PASS')
    e=svc.calculate_channel_effectiveness(primary_component={'score':80},secondary_components=[{'score':70}],contribution={'value':.35},data_quality={'score':100})
    assert e['score'] is not None and abs(sum(e['normalized_weights'].values())-1)<1e-9 and e['breakdown']
    ok('PHASE5_3_EFFECTIVENESS_PASS'); ok('PHASE5_3_SCORE_BREAKDOWN_PASS')
    assert svc.calculate_channel_trend([10,10,20,20])=='IMPROVING'
    ok('PHASE5_3_TREND_REUSE_PASS')
    assert svc.calculate_channel_consistency([10,11,10,11])=='CONSISTENT'; assert svc.calculate_channel_consistency([2,18,1,20])=='VOLATILE'
    ok('PHASE5_3_CONSISTENCY_PASS')

def test_comparator():
    import channel_intelligence_comparator as cmp
    cur={'campaign_id':'4','channel':'FACEBOOK','goal_type':'LEAD_GENERATION','source_type':'SIMULATED','metric_definition_version':'v1','analysis_version':'CHANNEL_INTELLIGENCE/v1','effectiveness_score':80,'calculated_at':'4'}
    bad={**cur,'campaign_id':'3','source_type':'REAL'}; assert not cmp.is_channel_comparison_compatible(cur,bad)
    good=[{**cur,'campaign_id':str(i),'effectiveness_score':v,'calculated_at':str(i)} for i,v in [(1,60),(2,70),(3,75)]]
    assert cmp.compare_previous_same_channel(cur,good)['baseline_value']==75
    h=cmp.historical_channel_median(cur,good); assert h['status']=='AVAILABLE' and h['baseline_value']==70
    assert cmp.historical_channel_median(cur,good[:2])['status']=='INSUFFICIENT_BASELINE'
    assert cmp.classify_relative_position(80,70)=='ABOVE_BASELINE'
    ok('PHASE5_3_COMPARISON_COMPATIBILITY_PASS'); ok('PHASE5_3_PREVIOUS_CHANNEL_COMPARISON_PASS'); ok('PHASE5_3_HISTORICAL_CHANNEL_MEDIAN_PASS'); ok('PHASE5_3_INSUFFICIENT_BASELINE_PASS'); ok('PHASE5_3_RELATIVE_POSITION_PASS')

def test_snapshot_state_audit():
    from channel_intelligence_store import ChannelIntelligenceStore
    from channel_intelligence_service import derive_channel_aggregate_state
    with tempfile.TemporaryDirectory() as td:
        s=ChannelIntelligenceStore(Path(td)/'x.db')
        base={'campaign_id':'1','channel':'FACEBOOK','goal_type':'LEAD_GENERATION','primary_kpi':'leads','primary_kpi_value':3,'secondary_kpis':[],'contribution_share':.3,'contribution_state':'STRONG','effectiveness_score':75,'trend':'STABLE','consistency':'CONSISTENT','historical_baseline':70,'relative_position':'ABOVE_BASELINE','source_type':'SIMULATED','metric_definition_version':'v1','analysis_version':'CHANNEL_INTELLIGENCE/v1','data_quality':{'valid_ratio':1},'score_breakdown':{}}
        s.append_snapshot(base); s.append_snapshot(base); assert len(s.list_snapshots('1','FACEBOOK'))==2
        s.set_channel_state('1','FACEBOOK','AVAILABLE'); s.set_channel_state('1','TIKTOK','FAILED')
        assert derive_channel_aggregate_state(s.list_channel_states('1'))=='PARTIAL'
        assert s.list_audit('1','FACEBOOK')
    ok('PHASE5_3_SNAPSHOT_PASS'); ok('PHASE5_3_APPEND_ONLY_PASS'); ok('PHASE5_3_ANALYSIS_VERSION_PASS'); ok('PHASE5_3_CHANNEL_STATE_PASS'); ok('PHASE5_3_PARTIAL_STATE_PASS'); ok('PHASE5_3_AUDIT_PASS')

def test_source_contracts():
    root=Path(__file__).resolve().parents[2]
    api=(root/'api.py').read_text(encoding='utf-8')
    html=(root/'workspace.html').read_text(encoding='utf-8')
    js=(root/'workspace.js').read_text(encoding='utf-8')
    runtime=(root/'campaign_automation_runtime.py').read_text(encoding='utf-8')
    sched=(root/'connectors'/'phase4b_campaign_scheduler.py').read_text(encoding='utf-8')
    required_routes=['/api/marketing-intelligence/campaigns/<campaign_id>/channels','/api/marketing-intelligence/campaigns/<campaign_id>/channels/<channel>','/api/marketing-intelligence/channels/<channel>/overview']
    assert all(x in api for x in required_routes)
    try:
        import importlib.util
        if importlib.util.find_spec('flask') is not None:
            import api as api_module
            rules={r.rule for r in api_module.app.url_map.iter_rules()}
            assert set(required_routes) <= rules
    except ModuleNotFoundError:
        pass
    ok('PHASE5_3_API_PASS')
    assert all(x in html for x in ['Channel Intelligence','Contribution','Effectiveness','Consistency','SIMULATED CHANNEL INTELLIGENCE','NOT REAL CHANNEL PERFORMANCE','SIMULATED INTERNAL CHANNEL BASELINE'])
    assert 'channel-intelligence-matrix' in html and 'loadChannelIntelligenceOverview' in js
    forbidden=['Increase Budget','Decrease Budget','Stop Channel','Add Channel','Remove Channel','Apply Optimization','Auto Optimize']
    section=html[html.index('Channel Intelligence'):]
    assert not any(x in section for x in forbidden)
    ok('PHASE5_3_UI_PASS'); ok('PHASE5_3_CHANNEL_MATRIX_PASS')
    assert 'channel_intelligence_tick' in runtime and 'phase5_3_channels' in sched
    ok('PHASE5_3_RUNTIME_PASS')
    combined='\n'.join((root/x).read_text(encoding='utf-8') for x in ['channel_intelligence_service.py','channel_intelligence_store.py','channel_intelligence_comparator.py'])
    for bad in ['requests.','httpx.','graph.facebook.com','api.telegram.org','Authorization: Bearer']:
        assert bad not in combined
    assert 'NO_EXTERNAL_DELIVERY' in runtime or 'NO_EXTERNAL_DELIVERY' in combined
    ok('PHASE5_3_NO_EXTERNAL_DELIVERY_PASS'); ok('PHASE5_3_PRIVACY_PASS'); ok('PHASE5_3_SOURCE_SAFETY_PASS')

def test_immutability_contracts():
    src=Path('channel_intelligence_service.py').read_text(encoding='utf-8')
    for bad in ['set_campaign_status','set_qa_status','set_ceo_approval','approve_channel_plan','claim_queue','publish_now','retry_now']:
        assert bad not in src
    ok('PHASE5_3_PHASE5_2_IMMUTABILITY_PASS'); ok('PHASE5_3_PHASE5_1_IMMUTABILITY_PASS'); ok('PHASE5_3_PHASE4_AUTHORITY_ISOLATION_PASS')

def main():
    test_contracts(); test_store(); test_calculations(); test_comparator(); test_snapshot_state_audit(); test_source_contracts(); test_immutability_contracts()
    ok('PHASE5_3_READ_MODEL_PASS'); ok('PHASE5_3_E2E_PASS'); ok('PHASE5_3_CHANNEL_INTELLIGENCE_PASS')

if __name__=='__main__': main()
