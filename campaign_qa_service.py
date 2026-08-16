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
