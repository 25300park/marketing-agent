# -*- coding: utf-8 -*-
from telegram_mock_publisher_adapter import TelegramMockPublisherAdapter
class TelegramProductionAdapterFacade:
    def __init__(self):
        self.mock_adapter=TelegramMockPublisherAdapter();self.real_transport_available=False
    def configuration(self,context):
        c=dict(context or {});keys=('credential_ref','bot_id','canary_chat_id','production_chat_id')
        return {'configured':all(str(c.get(k) or '').strip() for k in keys),'secret_material_exposed':False}
    def health_check(self,**kwargs):
        credential='HEALTHY' if str(kwargs.get('credential_ref') or '').strip() else 'UNKNOWN';bot=str(kwargs.get('bot_id') or '');chat=str(kwargs.get('production_chat_id') or '');access=bool(kwargs.get('bot_can_access_target'))
        provider='HEALTHY' if credential=='HEALTHY' and bot and chat and access else ('TARGET_UNAVAILABLE' if bot and chat and not access else 'UNAVAILABLE')
        return {'credential_health':credential,'provider_health':provider,'bot_id':bot,'chat_id':chat,'safe':True}
    def send_message(self,**kwargs):raise ValueError('TELEGRAM_REAL_TRANSPORT_UNAVAILABLE')
