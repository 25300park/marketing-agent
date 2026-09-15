# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib
import json
from mock_publisher_adapter import MockPublisherAdapter
from src.foundations.publishing_contracts import EXECUTION_MODE_NO_NETWORK, sha256_json
from src.foundations.campaign_contracts import ApprovalType

class CampaignMockPublishService:
    def __init__(self,base_store,ops_store,approval_service):
        self.base_store=base_store; self.ops_store=ops_store; self.approvals=approval_service
    def publish(self,campaign_id,*,channel,execution_mode='NO_NETWORK'):
        if str(execution_mode).upper()!='NO_NETWORK': raise ValueError('PHASE4A_LIVE_PUBLISH_DISABLED')
        if not self.approvals.has_current_approval(campaign_id,ApprovalType.FINAL_PUBLISH_APPROVAL): raise ValueError('PHASE4A_FINAL_APPROVAL_REQUIRED')
        op=self.ops_store.get_campaign_operation(campaign_id)
        if op is None or op.get('status') not in {'WAITING_FINAL_APPROVAL','PUBLISHING'}: raise ValueError('PHASE4A_NOT_READY_FOR_PUBLISH')
        campaign=self.base_store.get_campaign(campaign_id)
        self.ops_store.update_campaign_operation_status(campaign_id,'PUBLISHING')
        preview={'title':campaign.get('title',''),'objective':campaign.get('objective',''),'simulated':True,'external_delivery':'NO_EXTERNAL_DELIVERY'}
        payload_hash=sha256_json(preview)
        key=hashlib.sha256(f'{campaign_id}:{str(channel).upper()}:{payload_hash}'.encode()).hexdigest()
        request={
            'request_id':f'P4A-{key[:16]}','execution_mode':EXECUTION_MODE_NO_NETWORK,'channel':str(channel).upper(),
            'job_id':f'P4A-JOB-{campaign_id}','campaign_id':campaign_id,'content_id':f'P4A-CONTENT-{campaign_id}',
            'content_version':1,'content_hash':hashlib.sha256(str(campaign.get('objective','')).encode()).hexdigest(),
            'approval_id':f'P4A-FINAL-{campaign_id}','target_ref':f'MRHOMES_{str(channel).upper()}_SIMULATED',
            'preview_payload':preview,'preview_payload_hash':payload_hash,'idempotency_key':key,'publisher_agent_id':'10',
            'metadata':{'mock_outcome':'SUCCESS'},'credential_context':{},'credential_ref':'',
        }
        result=MockPublisherAdapter(str(channel).upper()).execute(request)
        if result.get('network_used') is not False: raise ValueError('PHASE4A_NETWORK_FORBIDDEN')
        receipt={
            'channel':result['channel'],'adapter_id':result['adapter_id'],'provider_reference':result['provider_reference'],
            'delivery_status':'MOCK_CONFIRMED' if result['status']=='SUCCESS' else 'MOCK_FAILED',
            'execution_mode':'NO_NETWORK','external_delivery':'NO_EXTERNAL_DELIVERY','network_used':False,
            'publisher_agent_id':'10','simulated':True,
        }
        saved=self.ops_store.add_mock_receipt(campaign_id,receipt)
        self.ops_store.append_audit_event(campaign_id,'MOCK_PUBLISH_CONFIRMED','AGENT','10',{'mock_receipt_id':saved['mock_receipt_id'],'channel':saved['channel']})
        return saved

# Phase 4-B channel approval guard -------------------------------------------
_phase4a_publish = CampaignMockPublishService.publish
def _phase4b_publish(self,campaign_id,*,channel,execution_mode='NO_NETWORK'):
    # Phase 4-A campaigns have no channel-level plans. Preserve their legacy
    # mock channel contract (including GENERIC) before applying Phase 4-B validation.
    if not self.ops_store.list_channel_plans(campaign_id):
        return _phase4a_publish(self,campaign_id,channel=channel,execution_mode=execution_mode)
    from src.foundations.campaign_contracts import validate_channel
    ch=validate_channel(channel)
    latest=self.ops_store.get_latest_channel_approval(campaign_id,ch)
    if not latest or latest.get('decision')!='APPROVED':
        raise ValueError('PHASE4B_CHANNEL_NOT_APPROVED')
    if ch in {'YOUTUBE','TIKTOK'}:
        if str(execution_mode).upper()!='NO_NETWORK': raise ValueError('PHASE4A_LIVE_PUBLISH_DISABLED')
        if not self.approvals.has_current_approval(campaign_id,ApprovalType.FINAL_PUBLISH_APPROVAL): raise ValueError('PHASE4A_FINAL_APPROVAL_REQUIRED')
        op=self.ops_store.get_campaign_operation(campaign_id)
        if op is None or op.get('status') not in {'WAITING_FINAL_APPROVAL','PUBLISHING'}: raise ValueError('PHASE4A_NOT_READY_FOR_PUBLISH')
        import hashlib
        ref='MOCK:'+hashlib.sha256(f'{campaign_id}:{ch}'.encode()).hexdigest()[:24]
        receipt={'channel':ch,'adapter_id':f'{ch.lower()}_phase4b_virtual_mock','provider_reference':ref,'delivery_status':'MOCK_CONFIRMED','execution_mode':'NO_NETWORK','external_delivery':'NO_EXTERNAL_DELIVERY','network_used':False,'publisher_agent_id':'10','simulated':True}
        saved=self.ops_store.add_mock_receipt(campaign_id,receipt)
        self.ops_store.append_audit_event(campaign_id,'MOCK_PUBLISH_CONFIRMED','AGENT','10',{'mock_receipt_id':saved['mock_receipt_id'],'channel':ch})
        return saved
    return _phase4a_publish(self,campaign_id,channel=ch,execution_mode=execution_mode)
CampaignMockPublishService.publish=_phase4b_publish
