# -*- coding: utf-8 -*-
def evaluate_credential_health(snapshot):
 s=str((snapshot or {}).get('health_state') or 'UNKNOWN').upper(); return {'health_state':s,'production_eligible':s=='HEALTHY'}
def evaluate_provider_health(snapshot):
 s=str((snapshot or {}).get('health_state') or 'UNKNOWN').upper(); return {'health_state':s,'production_eligible':s=='HEALTHY'}
