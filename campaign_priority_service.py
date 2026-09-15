# -*- coding: utf-8 -*-
from __future__ import annotations
from src.foundations.campaign_contracts import validate_campaign_priority
class CampaignPriorityService:
    RANK={'HIGH':0,'NORMAL':1,'LOW':2}
    def priority_rank(self,priority): return self.RANK[validate_campaign_priority(priority)]
    def aging_score(self,*,queued_at,claim_at):
        seconds=max(0.0,(claim_at-queued_at).total_seconds()); return int(seconds//3600)
    def sort_key(self,*,priority,queued_at,claim_at,sequence):
        return (self.priority_rank(priority),-self.aging_score(queued_at=queued_at,claim_at=claim_at),sequence)
