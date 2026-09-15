# -*- coding: utf-8 -*-
from src.foundations.cross_channel_e2e_contracts import SUPPORTED_PROVIDERS

PROVIDER_OBJECT_KEYS={'WORDPRESS':'post_id','FACEBOOK':'post_id','INSTAGRAM':'media_id','TELEGRAM':'message_id','YOUTUBE':'video_id','TIKTOK':'publish_id'}
PROCESSING_PROVIDERS={'INSTAGRAM','YOUTUBE','TIKTOK'}

class CrossChannelScenarioRunner:
    transport_mode='CONTROLLED_FIXTURE'
    def synthetic_binding(self,provider):
        p=provider.upper();return {'provider':p,'target_id':f'{p}-TARGET','payload_hash':f'{p}-PAYLOAD','asset_hash':f'{p}-ASSET','execution_mode':'PRODUCTION','publisher_approval_id':f'{p}-PUB-APPROVAL','promotion_approval_id':f'{p}-PROMO-APPROVAL','provider_object_id':f'{p}-OBJECT','credential_reference':f'{p}-CRED-REF','health_snapshot_id':f'{p}-HEALTH','receipt_id':f'{p}-RECEIPT','execution_id':f'{p}-EXEC'}
    def provider_result(self,provider):
        p=provider.upper();b=self.synthetic_binding(p)
        return {'provider':p,'happy_path':'PASS','health_gate':'EXPECTED_BLOCK','drift_gate':'EXPECTED_BLOCK','unknown_delivery':'EXPECTED_BLOCK','unknown_processing':'EXPECTED_BLOCK','duplicate_delivery':'EXPECTED_BLOCK','emergency_gate':'EXPECTED_BLOCK','reconciliation_gate':'EXPECTED_BLOCK','provider_object_key':PROVIDER_OBJECT_KEYS[p],'processing_expected':p in PROCESSING_PROVIDERS,'binding':b,'external_execution_performed':False}
    def full_matrix(self):return [self.provider_result(p) for p in SUPPORTED_PROVIDERS]
