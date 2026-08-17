# -*- coding: utf-8 -*-
from campaign_contracts import ApprovalType, CampaignStatus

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
