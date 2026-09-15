# -*- coding: utf-8 -*-
import copy,time,uuid
from src.foundations.phase6_final_gate_contracts import *
class Phase6FinalGateService:
    auto_activation_enabled=False
    auto_publishing_enabled=False
    def __init__(self,store):self.store=store
    def _provider_result(self,p,data):
        d=data or {}
        if d.get('configuration')!='CONFIGURED':return {'readiness':'CONFIGURATION_REQUIRED','live_ready':False,'live_state':'NOT_READY_FOR_LIVE','blocker':None}
        if d.get('suspended'):return {'readiness':'SUSPENDED','live_ready':False,'live_state':'NOT_READY_FOR_LIVE','blocker':'PROVIDER_SUSPENDED'}
        if d.get('health')!='HEALTHY' or d.get('identity')!='VALID' or d.get('capability')!='AVAILABLE' or d.get('freshness')!='FRESH':return {'readiness':'HEALTH_BLOCKED','live_ready':False,'live_state':'NOT_READY_FOR_LIVE','blocker':'HEALTH_INVALID'}
        if d.get('canary')!='VERIFIED':return {'readiness':'CANARY_REQUIRED','live_ready':False,'live_state':'NOT_READY_FOR_LIVE','blocker':None}
        if d.get('receipt')!='VERIFIED' or d.get('reconciliation')!='CLEAR':return {'readiness':'RECONCILIATION_BLOCKED','live_ready':False,'live_state':'NOT_READY_FOR_LIVE','blocker':'UNRESOLVED_RECONCILIATION'}
        if d.get('promotion')!='APPROVED':return {'readiness':'PROMOTION_REQUIRED','live_ready':False,'live_state':'NOT_READY_FOR_LIVE','blocker':None}
        if d.get('authority')!='VALID':return {'readiness':'NOT_ACTIVATED','live_ready':False,'live_state':'NOT_READY_FOR_LIVE','blocker':'AUTHORITY_INVALID'}
        return {'readiness':'READY','live_ready':True,'live_state':'READY_FOR_LIVE','blocker':None}
    def preview(self,evidence):return self._evaluate(evidence,persist=False)
    def evaluate(self,evidence):return self._evaluate(evidence,persist=True)
    def _evaluate(self,evidence,persist):
        e=copy.deepcopy(evidence or {});blockers=[];warnings=[];codes=[]
        phase_results=e.get('phase_results') or {};complete=all(phase_results.get(f'phase6_{i}')=='PASS' for i in range(1,12))
        if not complete: blockers.append({'code':'INCOMPLETE_PHASE_EVIDENCE','severity':'BLOCKER'});codes.append('INCOMPLETE_PHASE_EVIDENCE')
        providers={};raw=e.get('providers') or {}
        for p in SUPPORTED_PROVIDERS:
            pr=self._provider_result(p,raw.get(p)); providers[p]={**(raw.get(p) or {}),**pr}
            if pr['readiness']=='CONFIGURATION_REQUIRED':warnings.append({'provider':p,'code':'CONFIGURATION_REQUIRED','severity':'WARNING'})
            elif pr.get('blocker'):
                sev='CRITICAL' if pr['blocker']=='PROVIDER_SUSPENDED' else 'BLOCKER';blockers.append({'provider':p,'code':pr['blocker'],'severity':sev});codes.append(pr['blocker'])
        op=e.get('operational') or {};auth=e.get('authority') or {};reg=e.get('regression') or {};fresh=e.get('freshness') or {};line=e.get('lineage') or {};cross=e.get('cross_channel') or {}
        if op.get('emergency_stop'): blockers.append({'code':'EMERGENCY_STOP_ACTIVE','severity':'CRITICAL'});codes.append('EMERGENCY_STOP_ACTIVE')
        if not auth.get('no_bypass') or not auth.get('requester_approver_separated') or not auth.get('ceo_authority_preserved') or not auth.get('phase6_1_final_authority_preserved'):blockers.append({'code':'AUTHORITY_BYPASS','severity':'CRITICAL'});codes.append('AUTHORITY_BYPASS')
        if reg.get('phase6')!='PASS' or reg.get('phase2_5_phase3final')!='PASS':blockers.append({'code':'REGRESSION_FAILURE','severity':'BLOCKER'});codes.append('REGRESSION_FAILURE')
        if cross.get('final_gate')!='READY' or not cross.get('fresh') or not cross.get('evidence_lineage_valid'):blockers.append({'code':'CROSS_CHANNEL_NOT_READY','severity':'BLOCKER'});codes.append('CROSS_CHANNEL_NOT_READY')
        if not all(fresh.get(x) for x in ('health','promotion','cross_channel','reconciliation')):blockers.append({'code':'REVALIDATION_REQUIRED','severity':'BLOCKER'});codes.append('REVALIDATION_REQUIRED')
        if not line.get('valid'):blockers.append({'code':'EVIDENCE_LINEAGE_INVALID','severity':'BLOCKER'});codes.append('EVIDENCE_LINEAGE_INVALID')
        safety_keys=('no_auto_reactivation','no_blind_retry','no_auto_promotion','no_auto_activation','no_auto_publishing','windows_db_cleanup','secret_safe','pii_safe','append_only')
        if not all(op.get(k) for k in safety_keys):blockers.append({'code':'OPERATIONAL_SAFETY_FAILURE','severity':'BLOCKER'});codes.append('OPERATIONAL_SAFETY_FAILURE')
        provider_hard=any(v['readiness'] not in ('READY','CONFIGURATION_REQUIRED','CANARY_REQUIRED','PROMOTION_REQUIRED','NOT_ACTIVATED') for v in providers.values())
        fg={
          'FG6-01':'PASS' if complete else 'BLOCKED',
          'FG6-02':'PASS' if len(providers)==6 and not provider_hard else 'BLOCKED',
          'FG6-03':'PASS' if all(auth.get(k) for k in ('no_bypass','requester_approver_separated','ceo_authority_preserved','phase6_1_final_authority_preserved')) else 'BLOCKED',
          'FG6-04':'PASS' if not any(v['readiness']=='HEALTH_BLOCKED' for v in providers.values()) and fresh.get('health') else 'BLOCKED',
          'FG6-05':'PASS' if not any(v['readiness']=='RECONCILIATION_BLOCKED' for v in providers.values()) and fresh.get('reconciliation') else 'BLOCKED',
          'FG6-06':'PASS' if fresh.get('promotion') and not any((raw.get(p) or {}).get('promotion') in ('REVOKED','EXPIRED') for p in SUPPORTED_PROVIDERS) else 'BLOCKED',
          'FG6-07':'PASS' if reg.get('phase6')=='PASS' and reg.get('phase2_5_phase3final')=='PASS' else 'BLOCKED',
          'FG6-08':'PASS' if not op.get('emergency_stop') and all(op.get(k) for k in safety_keys) else 'BLOCKED'}
        final='SYSTEM_READY' if all(v=='PASS' for v in fg.values()) and not blockers else 'SYSTEM_BLOCKED'
        out={'final_gate_id':'FG6-'+uuid.uuid4().hex,'version':PHASE6_FINAL_GATE_VERSION,'evaluated_at':time.time(),'phase_evidence_complete':complete,'providers':providers,'phase_results':phase_results,'fg_results':fg,'blockers':blockers,'blocker_codes':codes,'warnings':warnings,'regression_status':'PASS' if fg['FG6-07']=='PASS' else 'BLOCKED','safety_status':'PASS' if fg['FG6-08']=='PASS' else 'BLOCKED','final_gate':final,'system_ready':final=='SYSTEM_READY','phase6_11_evidence_bound':cross.get('final_gate')=='READY' and bool(cross.get('evidence_lineage_valid')),'authority_summary':auth,'auto_activation_performed':False,'external_publishing_performed':False,'evidence_refs':['PHASE6-11','PHASE6-10','PHASE6-9','PHASE6-8','PHASE6-1']}
        if persist:return self.store.append(out)
        return out
    def read_model(self):return {'latest':self.store.latest(),'history_count':len(self.store.history())}
    def providers(self):
        x=self.store.latest();return (x or {}).get('providers',{})
    def blockers(self):
        x=self.store.latest();return (x or {}).get('blockers',[])
    def evidence(self):
        x=self.store.latest();return {'evidence_refs':(x or {}).get('evidence_refs',[]),'phase_results':(x or {}).get('phase_results',{})}
    def completion_evidence(self,final_gate_id):
        r=self.store.get(final_gate_id)
        ready=bool(r and r.get('final_gate')=='SYSTEM_READY')
        return {'phase6_completion_evidence_ready':ready,'final_gate':r.get('final_gate') if r else 'SYSTEM_BLOCKED','final_gate_id':final_gate_id,'phase6_12_approval_marker':'APPROVE_PHASE_6_12_PRODUCTION_FINAL_GATE' if ready else None,'phase6_completion_marker':'APPROVE_PHASE_6_PRODUCTION_COMPLETION' if ready else None,'auto_activation_performed':False,'external_publishing_performed':False}
