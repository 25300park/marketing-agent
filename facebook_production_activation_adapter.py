# -*- coding: utf-8 -*-
"""Phase 6-3 facade over existing Facebook publishing capability.

Current baseline only provides facebook_mock_publisher_adapter. Real network execution
therefore remains fail-closed until a dedicated real adapter exists in a later phase.
"""
from facebook_mock_publisher_adapter import FacebookMockPublisherAdapter

class FacebookProductionAdapterFacade:
    def __init__(self, execution_service=None):
        self.execution_service=execution_service
        self.real_transport_available=False
    def configuration(self, context):
        c=dict(context or {})
        ok=all(str(c.get(k) or '').strip() for k in ('credential_ref','canary_page_id','production_page_id','permission_policy_ref'))
        return {'configured':bool(ok),'secret_material_exposed':False}
    def health_check(self, **kwargs):
        required=set(kwargs.get('required_permissions') or [])
        granted=set(kwargs.get('granted_permissions') or [])
        permission='HEALTHY' if required and required.issubset(granted) else ('INSUFFICIENT_SCOPE' if required else 'UNKNOWN')
        credential='HEALTHY' if str(kwargs.get('credential_ref') or '').strip() else 'UNKNOWN'
        provider='HEALTHY' if credential=='HEALTHY' and permission=='HEALTHY' and str(kwargs.get('production_page_id') or '').strip() else 'UNAVAILABLE'
        return {'credential_health':credential,'permission_health':permission,'provider_health':provider,'page_id':str(kwargs.get('production_page_id') or ''),'safe':True}
    def execute_canary(self, **kwargs):
        raise ValueError('FACEBOOK_REAL_TRANSPORT_UNAVAILABLE')
