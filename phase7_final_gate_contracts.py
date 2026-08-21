VERSION='FINAL_LEARNING_OPTIMIZATION_GATE/v1'
DECISIONS=('READY','BLOCKED','STALE','INCOMPLETE')
DOMAINS=('FUNCTIONAL','LEARNING','EVIDENCE','AUTHORITY','EXECUTION','PROVIDER','SAFETY','ROLLBACK','RECONCILIATION','REGRESSION','OPERATIONS','DATA_PROTECTION')
REQUIRED_PHASES=tuple(f'7-{i}' for i in range(1,12))
PROVIDERS=('FACEBOOK','INSTAGRAM','GOOGLE','TIKTOK','YOUTUBE','WORDPRESS')
CRITICAL_BLOCKERS=(
'UNAUTHORIZED_APPROVAL','UNAUTHORIZED_EXECUTION','APPROVAL_BYPASS','BROKEN_APPROVAL_BINDING','PAYLOAD_DRIFT_EXECUTED',
'GUARDRAIL_BYPASS','EMERGENCY_STOP_BYPASS','PROVIDER_SUSPENSION_BYPASS','SENSITIVE_AUDIENCE_EXECUTION','BLIND_RETRY_AFTER_UNKNOWN',
'MISSING_RECONCILIATION','UNAUTHORIZED_ROLLBACK','BROKEN_EVIDENCE_LINEAGE','CROSS_PROVIDER_CONTAMINATION','SCENARIO_STATE_LEAKAGE',
'SECRET_LEAKAGE','RAW_SENSITIVE_PII_LEAKAGE','REGRESSION_FAILURE','PHASE7_11_E2E_CRITICAL_FAILURE')
WARNING_TYPES=('AGING_EVIDENCE','LOW_SAMPLE','INCONCLUSIVE_BUSINESS_OUTCOME','UNSUPPORTED_OPTIONAL_PROVIDER_CAPABILITY','LOW_CONFIDENCE_ATTRIBUTION','LIMITED_EXPERIMENT_SAMPLE','NON_CRITICAL_PROVIDER_DEGRADATION')
EVIDENCE_FIELDS=('evidence_id','phase','gate','source_type','source_ref','version','status','generated_at','expires_at','payload_hash','lineage_hash','critical_count','warning_count','authority_state','provider_scope','environment','immutable')
FINAL_GATE_FIELDS=('final_gate_id','version','phase7_version','decision','phase_results','domain_results','provider_results','critical_failures','warnings','evidence_count','evidence_hash','freshness_status','lineage_status','authority_status','regression_status','generated_at','expires_at')
FORBIDDEN_API_PATHS=('/force-ready','/override-critical','/execute','/approve','/publish','/activate-provider','/change-budget')
FORBIDDEN_UI_ACTIONS=('Force Ready','Ignore Critical','Approve Optimization','Execute Optimization','Activate Provider','Publish','Change Budget')
SECRET_PII_FIELDS=('api_key','oauth_token','access_token','refresh_token','password','credential','credentials','raw_pii','ssn','passport','religion','race','ethnicity')
