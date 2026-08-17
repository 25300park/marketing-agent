# -*- coding: utf-8 -*-
from __future__ import annotations

class CampaignSummaryService:
    def __init__(self,base_store,ops_store):
        self.base_store=base_store; self.ops_store=ops_store

    def generate(self,campaign_id,final_status):
        if str(final_status) not in {'COMPLETED','CANCELLED','FAILED'}:
            raise ValueError('CAMPAIGN_SUMMARY_TERMINAL_STATUS_REQUIRED')
        campaign=self.base_store.get_campaign(campaign_id)
        if campaign is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        tasks=self.base_store.list_campaign_tasks(campaign_id)
        approvals=self.ops_store.list_approvals(campaign_id)
        audits=self.ops_store.list_audit_events(campaign_id)
        escalations=self.ops_store.list_escalations(campaign_id)
        receipts=self.ops_store.list_mock_receipts(campaign_id)
        ops=self.ops_store.get_campaign_operation(campaign_id) or {}
        pin=self.ops_store.get_campaign_template_pin(campaign_id) or {}
        plans=self.ops_store.list_channel_plans(campaign_id)
        schedules=self.ops_store.list_schedules(campaign_id)
        channel_approvals=[]
        for p in plans:
            a=self.ops_store.get_latest_channel_approval(campaign_id,p['channel'])
            if a: channel_approvals.append(a)
        with self.ops_store._connect() as conn:
            amendments=[dict(r) for r in conn.execute('SELECT amendment_id,amendment_version,decision,requested_by,approver_id,reason,created_at,decided_at FROM marketing_campaign_amendments WHERE campaign_id=? ORDER BY amendment_id',(str(campaign_id),)).fetchall()]
            deadlines=[dict(r) for r in conn.execute('SELECT extension_id,current_end_at,proposed_end_at,minimum_extension_seconds,decision,approver_id,created_at,decided_at FROM marketing_campaign_deadline_extensions WHERE campaign_id=? ORDER BY extension_id',(str(campaign_id),)).fetchall()]
        summary={
            'campaign_id':campaign_id,
            'objective':campaign.get('objective',''),
            'final_status':str(final_status),
            'template':pin,
            'channel_plans':plans,
            'schedules':schedules,
            'participating_agents':sorted({str(t.get('assigned_agent_id','')).zfill(2) for t in tasks if t.get('assigned_agent_id')}),
            'task_statuses':{t['task_id']:(self.ops_store.get_task_operation(t['task_id']) or {}).get('status',t.get('status')) for t in tasks},
            'revision_count':sum(int((self.ops_store.get_task_operation(t['task_id']) or {}).get('revision_count',0)) for t in tasks),
            'retry_count':sum(int((self.ops_store.get_task_operation(t['task_id']) or {}).get('retry_count',0)) for t in tasks),
            'approval_history':approvals,
            'channel_approvals':channel_approvals,
            'amendments':amendments,
            'deadline_extensions':deadlines,
            'escalations':escalations,
            'mock_publish_results':receipts,
            'audit_event_count':len(audits),
            'performance_interpretation':None,
            'next_campaign_recommendation':None,
        }
        saved=self.ops_store.add_summary(campaign_id,final_status,summary)
        self.ops_store.update_campaign_operation_status(campaign_id,final_status)
        try: self.base_store.update_campaign_status(campaign_id,final_status)
        except ValueError:
            if final_status!='FAILED': raise
        self.ops_store.append_audit_event(campaign_id,'SUMMARY_CREATED','SYSTEM','ORCHESTRATOR',{'summary_id':saved['summary_id'],'final_status':final_status})
        return saved
