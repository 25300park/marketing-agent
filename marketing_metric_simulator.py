# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib
from datetime import datetime, timezone
from src.foundations.campaign_contracts import PHASE4B_CHANNELS

SIMULATOR_VERSION='v1'
# Deterministic test-only coefficients. These are not real platform benchmarks.
SIMULATION_PROFILES={
'WORDPRESS': {'exposure':37,'engagement':5,'click':4,'inquiry':2,'lead':1},
'FACEBOOK': {'exposure':53,'engagement':7,'click':5,'inquiry':3,'lead':2},
'INSTAGRAM': {'exposure':47,'engagement':8,'click':4,'inquiry':3,'lead':2},
'TELEGRAM': {'exposure':29,'engagement':6,'click':5,'inquiry':4,'lead':3},
'YOUTUBE': {'exposure':61,'engagement':6,'click':3,'inquiry':2,'lead':1},
'TIKTOK': {'exposure':67,'engagement':9,'click':4,'inquiry':2,'lead':1},
}

def simulation_seed(*,campaign_id,template_version_id,seed_hint=''):
    return hashlib.sha256(f'{campaign_id}|{template_version_id}|{seed_hint}'.encode()).hexdigest()

def simulation_run_key(*,campaign_id,simulator_version,seed):
    return hashlib.sha256(f'{campaign_id}|{simulator_version}|{seed}'.encode()).hexdigest()[:32]

def _bounded(seed, token, low, high):
    value=int(hashlib.sha256(f'{seed}|{token}'.encode()).hexdigest()[:12],16)
    return low + (value % (high-low+1))

class CampaignMetricSimulator:
    def __init__(self,metric_store,campaign_store): self.metric_store=metric_store; self.campaign_store=campaign_store
    def _campaign(self,campaign_id):
        c=self.campaign_store.get_campaign(campaign_id) if hasattr(self.campaign_store,'get_campaign') else (self.campaign_store.base_store.get_campaign(campaign_id) if hasattr(self.campaign_store,'base_store') else None)
        if c is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        return c
    def _channels(self,campaign_id,campaign):
        # Prefer explicit approved channel plan if available, otherwise campaign metadata, otherwise all six test channels.
        if hasattr(self.campaign_store,'list_channel_plans'):
            try:
                rows=self.campaign_store.list_channel_plans(campaign_id)
                if rows:
                    selected=[str(r.get('channel','')).upper() for r in rows if bool(r.get('approved_snapshot'))]
                    if not selected: raise ValueError('APPROVED_CHANNEL_PLAN_REQUIRED')
                    return [c for c in selected if c in PHASE4B_CHANNELS]
            except Exception: pass
        metadata=campaign.get('metadata') or {}
        selected=metadata.get('channels') or campaign.get('channels') or []
        selected=[str(c).upper() for c in selected if str(c).upper() in PHASE4B_CHANNELS]
        return selected or list(PHASE4B_CHANNELS)
    def simulate_campaign(self,campaign_id,*,seed_hint='',now=None):
        campaign=self._campaign(campaign_id)
        template_version_id=str(campaign.get('template_version_id') or campaign.get('template_version') or 'v1')
        seed=simulation_seed(campaign_id=campaign_id,template_version_id=template_version_id,seed_hint=seed_hint)
        run=self.metric_store.create_simulation_run(campaign_id,SIMULATOR_VERSION,seed)
        run_id=run['simulation_run_id']
        channels=self._channels(campaign_id,campaign)
        if run.get('status') == 'COMPLETED':
            existing=self.metric_store.list_metric_events(campaign_id=campaign_id)
            existing=[e for e in existing if e.get('simulation_run_id')==run_id]
            return {'simulation_run_id':run_id,'campaign_id':str(campaign_id),'source_type':'SIMULATED','simulator_version':SIMULATOR_VERSION,'events_created':0,'events_existing':len(existing),'channels':channels,'performance_mode':'SIMULATED','external_delivery':'NO_EXTERNAL_DELIVERY'}
        occurred=(now or datetime.fromisoformat(run['started_at'])).isoformat()
        self.metric_store.append_audit(campaign_id,'METRIC_SIMULATION_STARTED',{'simulation_run_id':run_id,'simulator_version':SIMULATOR_VERSION})
        created=0
        for channel in channels:
            p=SIMULATION_PROFILES[channel]
            base=_bounded(seed,channel,7,23)
            impressions=base*p['exposure']
            reach=max(1,int(impressions*0.78))
            views=max(1,int(reach*(0.62 if channel in {'YOUTUBE','TIKTOK'} else 0.48)))
            engagements=max(0,int(reach*p['engagement']/100))
            clicks=max(0,int(impressions*p['click']/100))
            inquiries=max(0,int(clicks*p['inquiry']/10))
            leads=max(0,int(inquiries*p['lead']/4))
            qualified=max(0,int(leads*0.6))
            appointments=max(0,int(qualified*0.5))
            conversions=max(0,int(appointments*0.4))
            spend=float(_bounded(seed,channel+'|spend',300,1200))
            revenue=float(conversions*_bounded(seed,channel+'|revenue',2500,7000))
            metrics={'impressions':impressions,'reach':reach,'views':views,'engagements':engagements,'clicks':clicks,'inquiries':inquiries,'leads':leads,'qualified_leads':qualified,'appointments':appointments,'conversions':conversions,'spend':spend,'revenue':revenue}
            for metric_type,value in metrics.items():
                before=len(self.metric_store.list_metric_events(campaign_id=campaign_id))
                self.metric_store.append_metric_event({'campaign_id':str(campaign_id),'channel':channel,'content_ref':f'{campaign_id}:{channel}:MASTER_ADAPTATION','metric_type':metric_type,'metric_value':value,'occurred_at':occurred,'source_type':'SIMULATED','source_ref':'PHASE5_1_SIMULATOR','simulation_run_id':run_id,'confidence':1.0,'quality':'VALID'})
                after=len(self.metric_store.list_metric_events(campaign_id=campaign_id)); created += max(0,after-before)
        self.metric_store.complete_simulation_run(run_id,'COMPLETED')
        self.metric_store.append_audit(campaign_id,'METRIC_SIMULATION_COMPLETED',{'simulation_run_id':run_id,'events_created':created})
        return {'simulation_run_id':run_id,'campaign_id':str(campaign_id),'source_type':'SIMULATED','simulator_version':SIMULATOR_VERSION,'events_created':created,'channels':channels,'performance_mode':'SIMULATED','external_delivery':'NO_EXTERNAL_DELIVERY'}
