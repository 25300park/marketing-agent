# -*- coding: utf-8 -*-
ROLES={'SYSTEM','OPERATOR','MARKETING_MANAGER','QA','CEO','SYSTEM_SECURITY','OPERATIONS_ADMIN','PUBLISHER'}
def _decision(role,action,allowed): return {'role':role,'action':action,'decision':'ALLOW' if allowed else 'DENY'}
def resolve_global_activation_authority(actor_role,action):
 role=str(actor_role or '').upper(); action=str(action or '').upper()
 allowed=(action in {'REQUEST_PRODUCTION'} and role in {'MARKETING_MANAGER','CEO'}) or (action in {'APPROVE_PRODUCTION'} and role=='CEO') or (action=='ENABLE_CANARY' and role in {'CEO','MARKETING_MANAGER'}) or (action in {'EMERGENCY_STOP'} and role in {'CEO','SYSTEM_SECURITY','OPERATIONS_ADMIN'}) or (action=='RELEASE_EMERGENCY_STOP' and role in {'CEO','SYSTEM_SECURITY'})
 return _decision(role,action,allowed)
def resolve_provider_activation_authority(actor_role,action):
 role=str(actor_role or '').upper(); action=str(action or '').upper()
 allowed=(action=='REQUEST_CANARY' and role in {'OPERATOR','MARKETING_MANAGER','CEO'}) or (action in {'ACTIVATE_CANARY','VERIFY_CANARY'} and role in {'MARKETING_MANAGER','CEO'}) or (action=='REQUEST_PRODUCTION' and role in {'MARKETING_MANAGER','CEO'}) or (action in {'APPROVE_PRODUCTION','ACTIVATE_PRODUCTION'} and role=='CEO') or (action in {'SUSPEND','REVOKE'} and role in {'CEO','SYSTEM_SECURITY','OPERATIONS_ADMIN'})
 return _decision(role,action,allowed)
def deny_precedence(decisions):
 return {'decision':'DENY' if any(d.get('decision')=='DENY' for d in decisions) else 'ALLOW'}
