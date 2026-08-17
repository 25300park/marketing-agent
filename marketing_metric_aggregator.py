# -*- coding: utf-8 -*-
from __future__ import annotations
from collections import defaultdict
from datetime import datetime,timezone

class MarketingMetricAggregator:
    def __init__(self,metric_store): self.metric_store=metric_store
    @staticmethod
    def _add(bucket,metric,value): bucket[metric]=float(bucket.get(metric,0))+float(value)
    def aggregate_campaign(self,campaign_id,*,calculated_at=None):
        events=self.metric_store.list_metric_events(campaign_id=campaign_id)
        campaign={}; channels=defaultdict(dict); contents=defaultdict(dict); daily=defaultdict(dict)
        for e in events:
            m=e['metric_type']; v=e['metric_value']; day=str(e['occurred_at'])[:10]
            self._add(campaign,m,v); self._add(channels[e['channel']],m,v); self._add(contents[e['content_ref']],m,v); self._add(daily[day],m,v)
        at=calculated_at or datetime.now(timezone.utc).isoformat()
        result={'campaign':campaign,'channels':dict(channels),'contents':dict(contents),'daily':dict(daily),'calculated_at':at,'source_type':'SIMULATED','definition_version':'v1'}
        self.metric_store.save_metric_snapshot({'campaign_id':str(campaign_id),'dimension':'CAMPAIGN','scope_key':str(campaign_id),'metrics':campaign,'definition_version':'v1','source_type':'SIMULATED','calculated_at':at})
        for k,v in channels.items(): self.metric_store.save_metric_snapshot({'campaign_id':str(campaign_id),'dimension':'CHANNEL','scope_key':k,'metrics':v,'definition_version':'v1','source_type':'SIMULATED','calculated_at':at})
        for k,v in contents.items(): self.metric_store.save_metric_snapshot({'campaign_id':str(campaign_id),'dimension':'CONTENT','scope_key':k,'metrics':v,'definition_version':'v1','source_type':'SIMULATED','calculated_at':at})
        for k,v in daily.items(): self.metric_store.save_metric_snapshot({'campaign_id':str(campaign_id),'dimension':'DAILY','scope_key':k,'metrics':v,'definition_version':'v1','source_type':'SIMULATED','calculated_at':at})
        return result
