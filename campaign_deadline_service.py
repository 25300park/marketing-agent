# -*- coding: utf-8 -*-
from __future__ import annotations
from datetime import datetime

class CampaignDeadlineService:
    def __init__(self, base_store=None, ops_store=None):
        self.base_store=base_store; self.ops_store=ops_store

    @staticmethod
    def _dt(v): return datetime.fromisoformat(str(v))

    def assess(self,*,campaign,schedules,now=None):
        due=self._dt(campaign['due_at']); latest=max([self._dt(x['scheduled_at']) for x in schedules],default=due)
        return {'at_risk':latest>due,'latest_scheduled_at':latest.isoformat(),'due_at':due.isoformat()}

    def propose_minimum_extension(self,*,campaign,schedules,now=None):
        due=self._dt(campaign['due_at']); latest=max([self._dt(x['scheduled_at']) for x in schedules],default=due)
        sec=max(0,int((latest-due).total_seconds()))
        return {'minimum_extension_seconds':sec,'current_end_at':due.isoformat(),'proposed_end_at':(latest if latest>due else due).isoformat()}

    def create_proposal(self,campaign_id,*,proposed_end_at,reason):
        if self.base_store is None or self.ops_store is None: raise ValueError('DEADLINE_STORE_REQUIRED')
        campaign=self.base_store.get_campaign(campaign_id)
        if campaign is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        current=self._dt(campaign['due_at']); proposed=self._dt(proposed_end_at)
        seconds=max(0,int((proposed-current).total_seconds()))
        if seconds<=0: raise ValueError('DEADLINE_EXTENSION_NOT_REQUIRED')
        row=self.ops_store.create_deadline_extension(campaign_id,current.isoformat(),proposed.isoformat(),seconds,reason)
        self.ops_store.add_escalation(campaign_id,'CAMPAIGN_END_RISK','DEADLINE_EXTENSION_REQUIRED',recommended_action='Review minimum extension proposal')
        self.ops_store.append_audit_event(campaign_id,'DEADLINE_EXTENSION_PROPOSED','SYSTEM','ORCHESTRATOR',{'extension_id':row['extension_id'],'minimum_extension_seconds':seconds})
        return row

    @staticmethod
    def _ceo(approver_id):
        if str(approver_id).upper()!='CEO': raise ValueError('DEADLINE_EXTENSION_CEO_REQUIRED')

    def approve_extension(self,extension_id,*,approver_id,note=''):
        self._ceo(approver_id)
        row=self.ops_store.get_deadline_extension(extension_id)
        if row is None: raise ValueError('DEADLINE_EXTENSION_NOT_FOUND')
        if row['decision']!='PENDING': raise ValueError('DEADLINE_EXTENSION_ALREADY_DECIDED')
        with self.base_store._connect() as conn:
            conn.execute('UPDATE marketing_campaigns SET due_at=?,updated_at=? WHERE campaign_id=?',(row['proposed_end_at'],self.base_store._now(),row['campaign_id'])); conn.commit()
        decided=self.ops_store.set_deadline_extension_decision(extension_id,'APPROVED',approver_id,note)
        self.ops_store.resolve_escalations(row['campaign_id'],'DEADLINE_EXTENSION_REQUIRED',approver_id,'APPROVED')
        self.ops_store.append_audit_event(row['campaign_id'],'DEADLINE_EXTENSION_APPROVED','CEO',approver_id,{'extension_id':int(extension_id),'proposed_end_at':row['proposed_end_at']})
        return decided

    def reject_extension(self,extension_id,*,approver_id,note=''):
        self._ceo(approver_id)
        row=self.ops_store.get_deadline_extension(extension_id)
        if row is None: raise ValueError('DEADLINE_EXTENSION_NOT_FOUND')
        if row['decision']!='PENDING': raise ValueError('DEADLINE_EXTENSION_ALREADY_DECIDED')
        for task in self.base_store.list_campaign_tasks(row['campaign_id']):
            if task.get('status') not in {'DONE','CANCELLED'}:
                self.base_store.update_campaign_task_status(task['task_id'],'CANCELLED',output={'workflow_reason':'DEADLINE_EXTENSION_REJECTED'})
                op=self.ops_store.get_task_operation(task['task_id'])
                if op: self.ops_store.update_task_operation(task['task_id'],status='CANCELLED')
        decided=self.ops_store.set_deadline_extension_decision(extension_id,'REJECTED',approver_id,note)
        self.ops_store.update_campaign_operation_status(row['campaign_id'],'CANCELLED')
        try: self.base_store.update_campaign_status(row['campaign_id'],'CANCELLED')
        except ValueError: pass
        self.ops_store.resolve_escalations(row['campaign_id'],'DEADLINE_EXTENSION_REQUIRED',approver_id,'REJECTED')
        self.ops_store.append_audit_event(row['campaign_id'],'DEADLINE_EXTENSION_REJECTED','CEO',approver_id,{'extension_id':int(extension_id)})
        return decided
