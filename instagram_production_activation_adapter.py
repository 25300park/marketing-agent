# -*- coding: utf-8 -*-
"""Phase 6-4 facade over existing Instagram mock publishing capability.

The current baseline exposes MOCK_INSTAGRAM only. Real Graph transport remains fail-closed.
"""
from instagram_mock_publisher_adapter import InstagramMockPublisherAdapter

class InstagramProductionAdapterFacade:
    def __init__(self):
        self.mock_adapter=InstagramMockPublisherAdapter();self.real_transport_available=False
    def configuration(self,context):
        c=dict(context or {});keys=('credential_ref','canary_account_id','production_account_id','linked_page_id','permission_policy_ref')
        return {'configured':all(str(c.get(k) or '').strip() for k in keys),'secret_material_exposed':False}
    def health_check(self,**kwargs):
        req=set(kwargs.get('required_permissions') or []);gr=set(kwargs.get('granted_permissions') or [])
        permission='HEALTHY' if req and req.issubset(gr) else ('INSUFFICIENT_SCOPE' if req else 'UNKNOWN')
        credential='HEALTHY' if str(kwargs.get('credential_ref') or '').strip() else 'UNKNOWN'
        account=str(kwargs.get('production_account_id') or '');page=str(kwargs.get('linked_page_id') or '')
        provider='HEALTHY' if credential=='HEALTHY' and permission=='HEALTHY' and account and page else 'UNAVAILABLE'
        return {'credential_health':credential,'permission_health':permission,'provider_health':provider,'instagram_account_id':account,'linked_page_id':page,'safe':True}
    def create_container(self,**kwargs):raise ValueError('INSTAGRAM_REAL_TRANSPORT_UNAVAILABLE')
    def publish_container(self,**kwargs):raise ValueError('INSTAGRAM_REAL_TRANSPORT_UNAVAILABLE')
