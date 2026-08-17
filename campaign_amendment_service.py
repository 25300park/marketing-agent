# -*- coding: utf-8 -*-
from __future__ import annotations
class CampaignAmendmentService:
    def __init__(self,base_store,ops_store): self.base=base_store; self.ops=ops_store
    def create(self,*,campaign_id,requested_by,changes,reason): return self.ops.create_amendment(campaign_id,requested_by,changes,reason)
    def record_strategic_impact(self,amendment_id,impact): return self.ops.record_amendment_impact(amendment_id,'CMO_STRATEGIC','CMO',impact)
    def record_execution_impact(self,amendment_id,*,affected_task_ids,supersede_task_ids=None):
        return self.ops.record_amendment_impact(amendment_id,'ORCHESTRATOR_EXECUTION','ORCHESTRATOR',{'affected_task_ids':list(affected_task_ids),'supersede_task_ids':list(supersede_task_ids or [])})

    def analyze_strategic_impact(self,amendment_id,analyzer=None):
        amendment=self.ops.get_amendment(amendment_id)
        if amendment is None: raise ValueError('AMENDMENT_NOT_FOUND')
        changes=amendment.get('changes') or {}
        if analyzer is None:
            impact={'affected_fields':sorted(changes.keys())}
        else:
            impact=analyzer(changes)
            if not isinstance(impact,dict): raise ValueError('AMENDMENT_CMO_IMPACT_INVALID')
        return self.record_strategic_impact(amendment_id,impact)

    def analyze_execution_impact(self,amendment_id):
        amendment=self.ops.get_amendment(amendment_id)
        if amendment is None: raise ValueError('AMENDMENT_NOT_FOUND')
        changes=amendment.get('changes') or {}
        channel_set=set()
        if isinstance(changes.get('channels'),list): channel_set.update(str(x).upper() for x in changes['channels'])
        if isinstance(changes.get('channel_plans'),dict): channel_set.update(str(x).upper() for x in changes['channel_plans'].keys())
        broad=bool(set(changes.keys()) & {'objective','key_message','target_audience','region','product','master_content'})
        affected=[]; supersede=[]
        for task in self.base.list_campaign_tasks(amendment['campaign_id']):
            inp=task.get('input') or {}; ch=str(inp.get('channel') or '').upper(); phase=str(inp.get('phase') or '').upper()
            if phase!='4-B': continue
            if broad or (ch and ch in channel_set):
                affected.append(task['task_id'])
                if task.get('status')=='DONE': supersede.append(task['task_id'])
        return self.record_execution_impact(amendment_id,affected_task_ids=affected,supersede_task_ids=supersede)

    def _impacts(self,amendment_id):
        with self.ops._connect() as conn: rows=conn.execute('SELECT * FROM marketing_campaign_amendment_impacts WHERE amendment_id=? ORDER BY impact_id',(int(amendment_id),)).fetchall()
        import json
        return [dict(r,impact=json.loads(r['impact_json'])) for r in rows]
    def approve_and_apply(self,amendment_id,*,approver_id,note=None):
        if str(approver_id).upper()!='CEO': raise ValueError('AMENDMENT_CEO_APPROVAL_REQUIRED')
        amendment=self.ops.get_amendment(amendment_id)
        if amendment is None: raise ValueError('AMENDMENT_NOT_FOUND')
        impacts=self._impacts(amendment_id)
        kinds={x['impact_type'] for x in impacts}
        if not {'CMO_STRATEGIC','ORCHESTRATOR_EXECUTION'}.issubset(kinds): raise ValueError('AMENDMENT_IMPACT_ANALYSIS_REQUIRED')
        affected=[]; superseded=set()
        for item in impacts:
            if item['impact_type']!='ORCHESTRATOR_EXECUTION': continue
            affected.extend(str(x) for x in item['impact'].get('affected_task_ids',[]))
            superseded.update(str(x) for x in item['impact'].get('supersede_task_ids',[]))
        changes=amendment.get('changes') or {}
        channel_plan_changes=changes.get('channel_plans') if isinstance(changes.get('channel_plans'),dict) else {}
        for channel,config in channel_plan_changes.items():
            if not isinstance(config,dict): raise ValueError('AMENDMENT_CHANNEL_PLAN_INVALID')
            frequency=config.get('frequency') or {}
            windows=config.get('windows') or []
            self.ops.upsert_channel_plan(amendment['campaign_id'],channel,frequency,windows,approved_snapshot=True,allow_amendment=True)
            self.ops.record_channel_approval(amendment['campaign_id'],channel,'HOLD','CEO','AMENDMENT_REAPPROVAL_REQUIRED')
        replanned=[]
        for tid in affected:
            original=self.base.get_campaign_task(tid)
            if original is None: continue
            if tid in superseded:
                op=self.ops.get_task_operation(tid)
                if op: self.ops.update_task_operation(tid,status='SUPERSEDED')
            replacement_id=f"{tid}-AM{int(amendment['amendment_version'])}"
            if self.base.get_campaign_task(replacement_id) is None:
                input_data=dict(original.get('input') or {})
                input_data.update({'phase':'4-B','amendment_id':int(amendment_id),'supersedes_task_id':tid})
                self.base.create_campaign_task({
                    'task_id':replacement_id,'campaign_id':original['campaign_id'],
                    'title':f"{original['title']} (Amendment {amendment['amendment_version']})",
                    'description':original.get('description',''),'status':'TODO',
                    'priority':original.get('priority','NORMAL'),'assigned_agent_id':original.get('assigned_agent_id',''),
                    'depends_on':list(original.get('depends_on') or []),'input':input_data,'output':{},'due_at':original.get('due_at'),
                })
            self.ops.initialize_task(replacement_id,task_version=int(amendment['amendment_version']))
            replanned.append(replacement_id)
        self.ops.set_amendment_decision(amendment_id,'APPROVED',approver_id,note)
        self.ops.resolve_escalations(amendment['campaign_id'],'AMENDMENT_APPROVAL_REQUIRED',approver_id,'APPROVED')
        self.ops.append_audit_event(amendment['campaign_id'],'AMENDMENT_APPLIED','CEO',approver_id,{
            'amendment_id':int(amendment_id),'replanned_task_ids':replanned,'superseded_task_ids':sorted(superseded)
        })
        return {'amendment_id':int(amendment_id),'replanned_task_ids':replanned,'superseded_task_ids':sorted(superseded)}

    def reject(self,amendment_id,*,approver_id,note=None):
        if str(approver_id).upper()!='CEO': raise ValueError('AMENDMENT_CEO_APPROVAL_REQUIRED')
        amendment=self.ops.get_amendment(amendment_id)
        if amendment is None: raise ValueError('AMENDMENT_NOT_FOUND')
        row=self.ops.set_amendment_decision(amendment_id,'REJECTED',approver_id,note)
        self.ops.resolve_escalations(amendment['campaign_id'],'AMENDMENT_APPROVAL_REQUIRED',approver_id,'REJECTED')
        return row
