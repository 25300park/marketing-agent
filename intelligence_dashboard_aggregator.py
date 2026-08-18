# -*- coding: utf-8 -*-
from __future__ import annotations
from datetime import datetime, timezone
from campaign_performance_store import CampaignPerformanceStore
from channel_intelligence_store import ChannelIntelligenceStore
from content_intelligence_store import ContentIntelligenceStore
from lead_conversion_store import LeadConversionStore
from cost_roi_store import CostROIStore
from recommendation_store import RecommendationStore
from optimization_store import OptimizationStore


def _parse_dt(value):
    if not value:return None
    try:
        dt=datetime.fromisoformat(str(value).replace('Z','+00:00'))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:return None

def calculate_freshness(*,calculated_at,now=None,stale_after_seconds=86400):
    now=_parse_dt(now) or datetime.now(timezone.utc); dt=_parse_dt(calculated_at)
    if not dt:return {'age_seconds':None,'freshness_state':'UNKNOWN'}
    age=max(0,int((now-dt).total_seconds()))
    return {'age_seconds':age,'freshness_state':'STALE' if age>int(stale_after_seconds) else 'FRESH'}

def normalize_source_projection(source_phase,payload):
    p=dict(payload or {}); snap=p.get('snapshot') if isinstance(p.get('snapshot'),dict) else p
    return {'source_phase':str(source_phase),'source_snapshot_id':snap.get('snapshot_id') if isinstance(snap,dict) else None,'analysis_version':snap.get('analysis_version') if isinstance(snap,dict) else None,'calculated_at':(snap.get('calculated_at') if isinstance(snap,dict) else None) or p.get('updated_at'),'payload':p}

def collect_dashboard_sources(base_store,campaign_id=None):
    perf=CampaignPerformanceStore(base_store); chans=ChannelIntelligenceStore(base_store); cont=ContentIntelligenceStore(base_store); fun=LeadConversionStore(base_store); costs=CostROIStore(base_store); recs=RecommendationStore(base_store); opts=OptimizationStore(base_store)
    campaign_ids=set()
    for r in perf.list_snapshots():campaign_ids.add(str(r['campaign_id']))
    for r in recs.list_current():campaign_ids.add(str(r['campaign_id']))
    for r in opts.list_states():campaign_ids.add(str(r['campaign_id']))
    if campaign_id is not None:campaign_ids={str(campaign_id)}
    campaigns={}
    for cid in sorted(campaign_ids):
        campaigns[cid]={
            'performance':{'state':perf.get_state(cid),'snapshot':perf.latest_snapshot(cid)},
            'channels':{'items':chans.list_snapshots(cid),'states':chans.list_channel_states(cid)},
            'contents':{'items':cont.list_snapshots(cid),'states':cont.list_content_states(cid)},
            'funnels':{'items':fun.list_snapshots(cid),'states':fun.list_scope_states(cid)},
            'cost_roi':{'items':costs.list_snapshots(cid),'states':costs.list_scope_states(cid)},
            'recommendations':{'analysis_state':recs.get_analysis_state(cid),'snapshots':recs.list_snapshots(cid),'current':recs.list_current(cid)},
            'optimizations':{'states':opts.list_states(cid)},
        }
    return {'campaigns':campaigns,'source_mode':'SIMULATED / DERIVED / INTERNAL'}

def build_data_quality_projection(source_bundle):
    counts={'AVAILABLE':0,'PARTIAL':0,'INSUFFICIENT_DATA':0,'FAILED':0}; issues=[]
    for cid,b in source_bundle.get('campaigns',{}).items():
        pst=(b['performance'].get('state') or {}).get('state','NOT_READY')
        if pst=='AVAILABLE':counts['AVAILABLE']+=1
        elif pst=='FAILED':counts['FAILED']+=1
        else:counts['PARTIAL']+=1
        for row in b['cost_roi'].get('items',[]):
            if str(row.get('currency_code') or 'UNSPECIFIED')=='UNSPECIFIED':issues.append({'campaign_id':cid,'issue':'Currency UNSPECIFIED'})
            dq=row.get('data_quality') or {}
            if isinstance(dq,dict) and dq.get('valid_ratio') is not None and dq.get('valid_ratio')<1:issues.append({'campaign_id':cid,'issue':'Incomplete Cost Data'})
        if not b['funnels'].get('items'):issues.append({'campaign_id':cid,'issue':'Missing Conversion Evidence'})
    state='FAILED' if counts['FAILED'] and not counts['AVAILABLE'] else ('PARTIAL' if issues or counts['FAILED'] or counts['PARTIAL'] else 'AVAILABLE')
    return {'state':state,'counts':counts,'issues':issues}
