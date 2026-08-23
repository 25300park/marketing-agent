# -*- coding: utf-8 -*-
from __future__ import annotations
from marketing_metric_simulator import CampaignMetricSimulator
from marketing_metric_aggregator import MarketingMetricAggregator
from marketing_kpi_service import MarketingKPIService

DISCLAIMER='NOT REAL MARKETING PERFORMANCE'

class MarketingIntelligenceService:
    def __init__(self,base_store,metric_store,campaign_store=None):
        self.base_store=base_store; self.metric_store=metric_store; self.campaign_store=campaign_store or base_store
    def get_state(self,campaign_id): return self.metric_store.get_state(campaign_id)
    def simulate_and_build(self,campaign_id,*,seed_hint=''):
        campaign=self.base_store.get_campaign(campaign_id) if hasattr(self.base_store,'get_campaign') else None
        if campaign is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        if str(campaign.get('status','')).upper() != 'COMPLETED': raise ValueError('INTELLIGENCE_CAMPAIGN_NOT_COMPLETED')
        if hasattr(self.campaign_store,'list_channel_plans'):
            plans=self.campaign_store.list_channel_plans(campaign_id)
            if not any(bool(p.get('approved_snapshot')) for p in plans): raise ValueError('APPROVED_CHANNEL_PLAN_REQUIRED')
        self.metric_store.set_state(campaign_id,'READY')
        try:
            self.metric_store.set_state(campaign_id,'SIMULATING')
            sim=CampaignMetricSimulator(self.metric_store,self.campaign_store).simulate_campaign(campaign_id,seed_hint=seed_hint)
            self.metric_store.set_state(campaign_id,'AGGREGATING')
            agg=MarketingMetricAggregator(self.metric_store).aggregate_campaign(campaign_id)
            kpis=MarketingKPIService(self.metric_store).build_and_store_snapshots(campaign_id,agg)
            state=self.metric_store.set_state(campaign_id,'AVAILABLE')
            return {'ok':True,'simulation':sim,'aggregation':agg,'kpi_snapshots':kpis,'state':state,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER,'external_delivery':'NO_EXTERNAL_DELIVERY'}
        except Exception as exc:
            self.metric_store.set_state(campaign_id,'FAILED',str(exc)); self.metric_store.append_audit(campaign_id,'METRIC_EVENT_REJECTED',{'error_code':type(exc).__name__}); raise
    def reaggregate(self,campaign_id):
        if hasattr(self.base_store,'get_campaign') and self.base_store.get_campaign(campaign_id) is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        self.metric_store.set_state(campaign_id,'AGGREGATING'); agg=MarketingMetricAggregator(self.metric_store).aggregate_campaign(campaign_id); kpis=MarketingKPIService(self.metric_store).build_and_store_snapshots(campaign_id,agg); self.metric_store.append_audit(campaign_id,'METRIC_REAGGREGATED',{}); self.metric_store.set_state(campaign_id,'AVAILABLE'); return {'aggregation':agg,'kpi_snapshots':kpis,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_campaign_metrics(self,campaign_id):
        items=self.metric_store.list_metric_events(campaign_id=campaign_id)
        simulated_spend=sum(float(x['metric_value']) for x in items if x['metric_type']=='spend')
        simulated_revenue=sum(float(x['metric_value']) for x in items if x['metric_type']=='revenue')
        return {'campaign_id':str(campaign_id),'items':items,'simulated_spend':simulated_spend,'simulated_revenue':simulated_revenue,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_campaign_kpis(self,campaign_id):
        with self.metric_store._connect() as conn:
            row=conn.execute('SELECT * FROM marketing_campaign_kpi_snapshots WHERE campaign_id=? ORDER BY calculated_at DESC LIMIT 1',(str(campaign_id),)).fetchone()
        snapshot=dict(row) if row else None
        if snapshot and isinstance(snapshot.get('snapshot_json'),str):
            import json
            snapshot['kpis']=json.loads(snapshot.pop('snapshot_json'))
        return {'campaign_id':str(campaign_id),'snapshot':snapshot,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_channel_metrics(self,channel): return {'channel':str(channel).upper(),'items':self.metric_store.list_metric_events(channel=channel),'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def list_simulation_runs(self,campaign_id=None): return {'items':self.metric_store.list_simulation_runs(campaign_id),'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_data_quality_summary(self):
        with self.metric_store._connect() as conn: rows=conn.execute('SELECT quality,COUNT(*) AS count FROM marketing_metric_events GROUP BY quality').fetchall()
        return {'quality':{r['quality']:r['count'] for r in rows},'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def list_overview(self):
        with self.metric_store._connect() as conn:
            events=conn.execute('SELECT COUNT(*) FROM marketing_metric_events').fetchone()[0]; campaigns=conn.execute('SELECT COUNT(DISTINCT campaign_id) FROM marketing_metric_events').fetchone()[0]
        return {'campaigns_with_metrics':campaigns,'metric_events':events,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER,'external_delivery':'NO_EXTERNAL_DELIVERY'}
