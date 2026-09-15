# -*- coding: utf-8 -*-
from src.foundations.campaign_contracts import ApprovalType, CampaignStatus

class CampaignApprovalService:
    def __init__(self, ops_store): self.store=ops_store
    @staticmethod
    def _ceo(approver_id):
        if str(approver_id).upper() != 'CEO': raise ValueError('CAMPAIGN_APPROVAL_CEO_REQUIRED')
    def approve_brief(self,campaign_id,approver_id,note=''):
        self._ceo(approver_id)
        row=self.store.add_approval(campaign_id,ApprovalType.BRIEF_APPROVAL,'APPROVED',approver_id,note)
        self.store.update_campaign_operation_status(campaign_id,CampaignStatus.APPROVED)
        self.store.append_audit_event(campaign_id,'BRIEF_APPROVED','CEO',approver_id,{'approval_id':row['approval_id']})
        return row
    def approve_final_publish(self,campaign_id,approver_id,note=''):
        self._ceo(approver_id)
        row=self.store.add_approval(campaign_id,ApprovalType.FINAL_PUBLISH_APPROVAL,'APPROVED',approver_id,note)
        self.store.append_audit_event(campaign_id,'FINAL_APPROVED','CEO',approver_id,{'approval_id':row['approval_id']})
        return row
    def has_current_approval(self,campaign_id,approval_type):
        rows=[r for r in self.store.list_approvals(campaign_id) if r['approval_type']==approval_type]
        return bool(rows and rows[-1]['decision']=='APPROVED')

# Phase 4-B campaign-wide final approval with per-channel hold ----------------
def _phase4b_final_approve_campaign(self,campaign_id,approver_id,*,hold_channels=None,note=''):
    self._ceo(approver_id)
    hold={str(x).upper() for x in (hold_channels or [])}
    row=self.approve_final_publish(campaign_id,approver_id,note)
    plans=self.store.list_channel_plans(campaign_id)
    for p in plans:
        decision='HOLD' if p['channel'] in hold else 'APPROVED'
        self.store.record_channel_approval(campaign_id,p['channel'],decision,approver_id,note)
        self.store.append_audit_event(campaign_id,'CHANNEL_'+decision,'CEO',approver_id,{'channel':p['channel']})
    return {'approval':row,'hold_channels':sorted(hold)}

def _phase4b_release_channel_hold(self,campaign_id,channel,approver_id,*,approve=True,note=''):
    self._ceo(approver_id)
    latest=self.store.get_latest_channel_approval(campaign_id,channel)
    if not latest or latest['decision']!='HOLD': raise ValueError('CHANNEL_NOT_ON_HOLD')
    decision='APPROVED' if approve else 'REJECTED'
    return self.store.record_channel_approval(campaign_id,channel,decision,approver_id,note)

CampaignApprovalService.final_approve_campaign=_phase4b_final_approve_campaign
CampaignApprovalService.release_channel_hold=_phase4b_release_channel_hold
