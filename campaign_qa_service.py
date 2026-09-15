# -*- coding: utf-8 -*-
from __future__ import annotations
import json

class CampaignQaService:
    def __init__(self, base_store, ops_store, orchestrator):
        self.base_store=base_store; self.ops_store=ops_store; self.orchestrator=orchestrator
    def _latest_qa_task(self,campaign_id):
        tasks=[t for t in self.base_store.list_campaign_tasks(campaign_id) if str(t.get('assigned_agent_id','')).zfill(2)=='09' and t.get('status')=='DONE']
        return tasks[-1] if tasks else None
    def process_latest(self,campaign_id):
        task=self._latest_qa_task(campaign_id)
        if task is None: raise ValueError('QA_RESULT_NOT_AVAILABLE')
        result=(task.get('output') or {}).get('structured_result') or {}
        decision=str(result.get('decision','')).upper()
        if decision not in {'PASS','REVISE','BLOCK'}: raise ValueError('QA_DECISION_INVALID')
        reason=str(result.get('reason',''))
        responsible=[str(x) for x in result.get('responsible_task_keys',[])]
        op=self.ops_store.get_campaign_operation(campaign_id)
        rev=int(op.get('revision_count',0))
        with self.ops_store._connect() as conn:
            conn.execute('INSERT INTO marketing_campaign_qa_history(campaign_id,decision,reason,revision_no,responsible_task_keys_json,created_at) VALUES(?,?,?,?,?,?)',(campaign_id,decision,reason,rev,json.dumps(responsible),self.ops_store._now())); conn.commit()
        if decision=='PASS':
            self.ops_store.update_campaign_operation_status(campaign_id,'WAITING_FINAL_APPROVAL')
            self.ops_store.append_audit_event(campaign_id,'QA_PASS','AGENT','09',{'reason':reason})
            return {'decision':'PASS','revision_count':rev}
        if decision=='BLOCK':
            self.ops_store.update_campaign_operation_status(campaign_id,'ESCALATED')
            self.ops_store.add_escalation(campaign_id,'QA_BLOCK','QA_BLOCK_REVIEW',task_id=task['task_id'])
            self.ops_store.append_audit_event(campaign_id,'QA_BLOCK','AGENT','09',{'reason':reason})
            return {'decision':'BLOCK','revision_count':rev,'escalated':True}
        if rev >= 2:
            self.ops_store.update_campaign_operation_status(campaign_id,'ESCALATED')
            self.ops_store.add_escalation(campaign_id,'QA_REVISION_EXHAUSTED','QA_BLOCK_REVIEW',task_id=task['task_id'])
            self.ops_store.append_audit_event(campaign_id,'ESCALATION_CREATED','SYSTEM','ORCHESTRATOR',{'reason':'QA_REVISION_EXHAUSTED'})
            return {'decision':'REVISE','revision_count':rev,'escalated':True}
        new_rev=rev+1
        with self.ops_store._connect() as conn:
            conn.execute('UPDATE marketing_campaign_operations SET revision_count=?,updated_at=? WHERE campaign_id=?',(new_rev,self.ops_store._now(),campaign_id)); conn.commit()
        target_ids=[]
        for key in responsible:
            tid=key if key.startswith(campaign_id) else f'{campaign_id}-A{str(key).zfill(2)}'
            t=self.base_store.get_campaign_task(tid)
            if t:
                self.base_store.update_campaign_task_status(tid,'READY',output={'workflow_reason':'QA_REVISE','revision_no':new_rev})
                top=self.ops_store.get_task_operation(tid)
                self.ops_store.update_task_operation(tid,status='REVISING',revision_count=int(top.get('revision_count',0))+1,result_ref='')
                target_ids.append(tid)
        # QA must rerun after targeted work.
        self.base_store.update_campaign_task_status(task['task_id'],'TODO',output={'workflow_reason':'WAITING_REVISION','revision_no':new_rev})
        self.ops_store.update_task_operation(task['task_id'],status='PLANNED',result_ref='')
        self.ops_store.append_audit_event(campaign_id,'QA_REVISE','AGENT','09',{'revision_no':new_rev,'tasks':target_ids})
        return {'decision':'REVISE','revision_count':new_rev,'rework_task_ids':target_ids}

# Phase 4-B scoped QA ---------------------------------------------------------
def _record_phase4b_qa(self,campaign_id,*,scope,decision,task_id,reason='',channel=None):
    import json
    scope=str(scope).upper(); decision=str(decision).upper()
    if scope not in {'MASTER','CHANNEL'}: raise ValueError('PHASE4B_QA_SCOPE_INVALID')
    if decision not in {'PASS','REVISE','BLOCK'}: raise ValueError('QA_DECISION_INVALID')
    if scope=='CHANNEL':
        from src.foundations.campaign_contracts import validate_channel
        channel=validate_channel(channel)
    op=self.ops_store.get_task_operation(task_id)
    task=self.base_store.get_campaign_task(task_id)
    if op is None or task is None: raise ValueError('TASK_OPERATION_NOT_FOUND')
    revision_count=int(op.get('revision_count',0))
    if decision=='REVISE': revision_count += 1
    with self.ops_store._connect() as conn:
        conn.execute('INSERT INTO marketing_campaign_qa_history(campaign_id,decision,reason,revision_no,responsible_task_keys_json,created_at) VALUES(?,?,?,?,?,?)',
                     (str(campaign_id),decision,str(reason),revision_count,json.dumps([str(task_id)]),self.ops_store._now())); conn.commit()
    result={'scope':scope,'decision':decision,'revision_count':revision_count,'channel':channel,'escalated':False}
    if decision=='PASS':
        self.ops_store.update_task_operation(task_id,status='COMPLETED',revision_count=revision_count)
        self.ops_store.append_audit_event(campaign_id,f'{scope}_QA_PASS','AGENT','09',{'task_id':task_id,'channel':channel},task_id=task_id)
        return result
    if decision=='REVISE' and revision_count<=2:
        source_id=(task.get('input') or {}).get('source_task_id')
        if source_id and self.base_store.get_campaign_task(source_id):
            self.base_store.update_campaign_task_status(source_id,'READY',output={'workflow_reason':'PHASE4B_QA_REVISE','revision_no':revision_count})
            source_op=self.ops_store.get_task_operation(source_id)
            if source_op:
                self.ops_store.update_task_operation(source_id,status='REVISING',revision_count=int(source_op.get('revision_count',0))+1,result_ref='')
        self.base_store.update_campaign_task_status(task_id,'TODO',output={'workflow_reason':'WAITING_REVISION','revision_no':revision_count})
        self.ops_store.update_task_operation(task_id,status='PLANNED',revision_count=revision_count,result_ref='')
        self.ops_store.append_audit_event(campaign_id,f'{scope}_QA_REVISE','AGENT','09',{'task_id':task_id,'source_task_id':source_id,'revision_count':revision_count,'channel':channel},task_id=task_id)
        return result
    result['escalated']=True
    self.base_store.update_campaign_task_status(task_id,'BLOCKED',output={'workflow_reason':'PHASE4B_QA_ESCALATED','decision':decision,'revision_no':revision_count})
    if scope=='MASTER':
        self.ops_store.update_task_operation(task_id,status='ESCALATED',revision_count=revision_count)
        self.ops_store.update_campaign_operation_status(campaign_id,'ESCALATED')
        reason_code='QA_BLOCK' if decision=='BLOCK' else 'QA_REVISION_EXHAUSTED'
        self.ops_store.add_escalation(campaign_id,reason_code,'QA_BLOCK_REVIEW',task_id=task_id)
    else:
        self.ops_store.update_task_operation(task_id,status='ESCALATED',revision_count=revision_count)
        self.ops_store.record_channel_approval(campaign_id,channel,'HOLD','09',reason)
        self.ops_store.add_escalation(campaign_id,'CHANNEL_QA_BLOCK','QA_BLOCK_REVIEW',task_id=task_id)
    self.ops_store.append_audit_event(campaign_id,f'{scope}_QA_ESCALATED','AGENT','09',{'task_id':task_id,'decision':decision,'channel':channel,'revision_count':revision_count},task_id=task_id)
    return result
CampaignQaService.record_phase4b_qa=_record_phase4b_qa
