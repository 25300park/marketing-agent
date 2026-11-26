# -*- coding: utf-8 -*-
"""
Phase 2-K — Campaign Dashboard

Read-only operational aggregation for Campaign -> Brief -> Content -> Creative
-> Fact/Claim -> QA -> CEO -> Publisher Job -> Queue.

No workflow authority is granted here. The dashboard reflects persisted truth.
"""

from __future__ import annotations


class CampaignDashboardService:
    def __init__(self, store):
        self.store = store

    @staticmethod
    def _count_by_status(rows, key="status"):
        counts = {}
        for row in rows:
            value = str(row.get(key, "UNKNOWN") or "UNKNOWN")
            counts[value] = counts.get(value, 0) + 1
        return counts

    def _rows(self, sql, params=()):
        with self.store._connect() as conn:
            return [dict(row) for row in conn.execute(sql, params).fetchall()]

    def _campaign_content_ids(self, campaign_id):
        rows = self.store.list_content_workflows(
            campaign_id=campaign_id,
            limit=1000,
        )
        return [str(row["content_id"]) for row in rows]

    def _in_clause(self, values):
        return ",".join("?" for _ in values)

    def build_campaign_snapshot(self, campaign_id):
        campaign = self.store.get_campaign(campaign_id)
        if campaign is None:
            raise ValueError("CAMPAIGN_NOT_FOUND")

        briefs = self.store.list_campaign_briefs(
            campaign_id,
            limit=1000,
        )
        contents = self.store.list_content_workflows(
            campaign_id=campaign_id,
            limit=1000,
        )
        content_ids = [str(item["content_id"]) for item in contents]

        creatives = []
        assets = []
        claims = []
        qa_reviews = []
        ceo_approvals = []
        publisher_jobs = []
        queue = []

        if content_ids:
            placeholders = self._in_clause(content_ids)

            creatives = self._rows(
                f"""
                SELECT *
                FROM marketing_creative_briefs
                WHERE content_id IN ({placeholders})
                ORDER BY created_at ASC
                """,
                tuple(content_ids),
            )
            assets = self._rows(
                f"""
                SELECT *
                FROM marketing_assets
                WHERE content_id IN ({placeholders})
                ORDER BY created_at ASC
                """,
                tuple(content_ids),
            )
            claims = self._rows(
                f"""
                SELECT *
                FROM marketing_content_claims
                WHERE content_id IN ({placeholders})
                ORDER BY created_at ASC
                """,
                tuple(content_ids),
            )
            qa_reviews = self._rows(
                f"""
                SELECT *
                FROM marketing_qa_reviews
                WHERE content_id IN ({placeholders})
                ORDER BY created_at ASC
                """,
                tuple(content_ids),
            )
            ceo_approvals = self._rows(
                f"""
                SELECT *
                FROM marketing_ceo_approvals
                WHERE content_id IN ({placeholders})
                ORDER BY created_at ASC
                """,
                tuple(content_ids),
            )
            publisher_jobs = self._rows(
                f"""
                SELECT *
                FROM marketing_publisher_jobs
                WHERE content_id IN ({placeholders})
                ORDER BY created_at ASC
                """,
                tuple(content_ids),
            )

            job_ids = [
                str(item["job_id"])
                for item in publisher_jobs
            ]
            if job_ids:
                job_placeholders = self._in_clause(job_ids)
                queue = self._rows(
                    f"""
                    SELECT *
                    FROM marketing_publish_queue
                    WHERE job_id IN ({job_placeholders})
                    ORDER BY created_at ASC
                    """,
                    tuple(job_ids),
                )

        blocked_count = (
            sum(
                1 for item in qa_reviews
                if item.get("status") in {"BLOCK", "REVISE"}
            )
            + sum(
                1 for item in ceo_approvals
                if item.get("status") == "REJECTED"
            )
            + sum(
                1 for item in publisher_jobs
                if item.get("status") == "CANCELLED"
            )
            + sum(
                1 for item in queue
                if item.get("status") in {"FAILED", "CANCELLED"}
            )
        )

        awaiting_qa = sum(
            1 for item in contents
            if item.get("workflow_status") == "REVIEW_READY"
        ) - sum(
            1 for item in qa_reviews
            if item.get("status") in {"PASS", "REVISE", "BLOCK"}
        )
        awaiting_qa = max(0, awaiting_qa)

        awaiting_ceo = sum(
            1 for item in qa_reviews
            if item.get("status") == "PASS"
        ) - sum(
            1 for item in ceo_approvals
            if item.get("status") in {"APPROVED", "REJECTED", "REVOKED"}
        )
        awaiting_ceo = max(0, awaiting_ceo)

        publish_waiting = sum(
            1 for item in publisher_jobs
            if item.get("status") in {"READY", "PREVIEW_READY"}
        )

        queue_failed = sum(
            1 for item in queue
            if item.get("status") == "FAILED"
        )

        stage = "CAMPAIGN"
        if briefs:
            stage = "BRIEF"
        if contents:
            stage = "CONTENT"
        if creatives or assets:
            stage = "CREATIVE"
        if claims:
            stage = "FACT_BINDING"
        if qa_reviews:
            stage = "QA"
        if ceo_approvals:
            stage = "CEO_APPROVAL"
        if publisher_jobs:
            stage = "PUBLISHER"
        if queue:
            stage = "QUEUE"
        if any(item.get("status") == "DISPATCHED" for item in queue):
            stage = "DISPATCHED"

        health = "NORMAL"
        if blocked_count or queue_failed:
            health = "ATTENTION"
        if queue_failed:
            health = "BLOCKED"

        return {
            "campaign": campaign,
            "summary": {
                "current_stage": stage,
                "health": health,
                "blocked_count": blocked_count,
                "awaiting_qa": awaiting_qa,
                "awaiting_ceo": awaiting_ceo,
                "publish_waiting": publish_waiting,
                "queue_failed": queue_failed,
            },
            "counts": {
                "briefs": len(briefs),
                "contents": len(contents),
                "creative_briefs": len(creatives),
                "assets": len(assets),
                "claims": len(claims),
                "qa_reviews": len(qa_reviews),
                "ceo_approvals": len(ceo_approvals),
                "publisher_jobs": len(publisher_jobs),
                "queue_items": len(queue),
            },
            "status_counts": {
                "content": self._count_by_status(
                    contents,
                    "workflow_status",
                ),
                "asset": self._count_by_status(assets),
                "claim": self._count_by_status(claims),
                "qa": self._count_by_status(qa_reviews),
                "ceo": self._count_by_status(ceo_approvals),
                "publisher": self._count_by_status(publisher_jobs),
                "queue": self._count_by_status(queue),
            },
            "pipeline": {
                "briefs": briefs,
                "contents": contents,
                "creative_briefs": creatives,
                "assets": assets,
                "claims": claims,
                "qa_reviews": qa_reviews,
                "ceo_approvals": ceo_approvals,
                "publisher_jobs": publisher_jobs,
                "queue": queue,
            },
        }

    def build_overview(self, limit=100):
        campaigns = self.store.list_campaigns(
            limit=max(1, min(int(limit), 1000))
        )
        snapshots = [
            self.build_campaign_snapshot(
                campaign["campaign_id"]
            )
            for campaign in campaigns
        ]

        return {
            "campaign_count": len(snapshots),
            "attention_count": sum(
                1
                for item in snapshots
                if item["summary"]["health"] != "NORMAL"
            ),
            "awaiting_qa": sum(
                item["summary"]["awaiting_qa"]
                for item in snapshots
            ),
            "awaiting_ceo": sum(
                item["summary"]["awaiting_ceo"]
                for item in snapshots
            ),
            "publish_waiting": sum(
                item["summary"]["publish_waiting"]
                for item in snapshots
            ),
            "queue_failed": sum(
                item["summary"]["queue_failed"]
                for item in snapshots
            ),
            "campaigns": [
                {
                    "campaign": item["campaign"],
                    "summary": item["summary"],
                    "counts": item["counts"],
                    "status_counts": item["status_counts"],
                }
                for item in snapshots
            ],
        }

# Phase 4-A operations read model -------------------------------------
def _build_phase4a_snapshot(self,campaign_id,ops_store=None):
    from src.foundations.campaign_contracts import calculate_campaign_progress
    if ops_store is None:
        from campaign_operations_store import CampaignOperationsStore
        ops_store=CampaignOperationsStore(self.store)
    campaign=self.store.get_campaign(campaign_id)
    if campaign is None: raise ValueError('CAMPAIGN_NOT_FOUND')
    op=ops_store.get_campaign_operation(campaign_id)
    tasks=self.store.list_campaign_tasks(campaign_id)
    approvals=ops_store.list_approvals(campaign_id)
    escalations=ops_store.list_escalations(campaign_id,open_only=True)
    receipts=ops_store.list_mock_receipts(campaign_id)
    summary=ops_store.get_latest_summary(campaign_id)
    done=sum(1 for t in tasks if t.get('status')=='DONE' and str(t.get('assigned_agent_id','')).zfill(2)!='09')
    prod=sum(1 for t in tasks if str(t.get('assigned_agent_id','')).zfill(2)!='09') or 1
    has_brief=bool(self.store.get_latest_campaign_brief(campaign_id,status='READY'))
    qa_done=any(str(t.get('assigned_agent_id','')).zfill(2)=='09' and t.get('status')=='DONE' for t in tasks)
    final_approved=any(r['approval_type']=='FINAL_PUBLISH_APPROVAL' and r['decision']=='APPROVED' for r in approvals)
    stages={'brief':1.0 if has_brief and any(r['approval_type']=='BRIEF_APPROVAL' and r['decision']=='APPROVED' for r in approvals) else 0.0,
            'planning':1.0 if op and op.get('status') not in {'WAITING_APPROVAL','APPROVED'} else 0.0,
            'production':min(1.0,done/prod),'qa':1.0 if qa_done else 0.0,'final_approval':1.0 if final_approved else 0.0,'mock_publish':1.0 if receipts else 0.0}
    from campaign_wordpress_draft_bridge import CampaignWordPressDraftBridge
    from campaign_facebook_bridge import CampaignFacebookBridge
    from campaign_instagram_bridge import CampaignInstagramBridge
    from campaign_publishing_scheduler import CampaignPublishingScheduler
    from campaign_analytics_service import CampaignAnalyticsService
    wp_draft=CampaignWordPressDraftBridge(self.store,ops_store,None).draft_summary(campaign_id,campaign=campaign)
    fb_post=CampaignFacebookBridge(self.store,ops_store,None).facebook_summary(campaign_id,campaign=campaign)
    ig_post=CampaignInstagramBridge(self.store,ops_store,None).instagram_summary(campaign_id,campaign=campaign)
    schedules=CampaignPublishingScheduler(self.store,ops_store,None).list_schedules(campaign_id=campaign_id)
    analytics=CampaignAnalyticsService(self.store,ops_store).campaign_analytics(campaign_id,campaign=campaign)
    return {'campaign':campaign,'operation':op,'progress':calculate_campaign_progress(stages),'tasks':tasks,
            'active_agents':[t.get('assigned_agent_id') for t in tasks if t.get('status')=='IN_PROGRESS'],
            'qa':{'done':qa_done,'revision_count':int((op or {}).get('revision_count',0))},
            'retry_count':sum(int((ops_store.get_task_operation(t['task_id']) or {}).get('retry_count',0)) for t in tasks),
            'approvals':approvals,'escalations':escalations,
            'mock_publish':receipts[-1] if receipts else {'delivery_status':'NOT_STARTED','external_delivery':'NO_EXTERNAL_DELIVERY','simulated':True},
            'wordpress_draft':wp_draft,
            'facebook':fb_post,
            'instagram':ig_post,
            'schedules':schedules,
            'analytics':analytics,
            'summary':summary}
CampaignDashboardService.build_phase4a_snapshot=_build_phase4a_snapshot

# Phase 4-B Action Required projection ---------------------------------------
def _phase4b_action_required(self,campaign_id,now=None):
    from datetime import datetime, timezone
    ops=getattr(self,'ops_store',None)
    if ops is None: raise ValueError('PHASE4B_OPS_STORE_REQUIRED')
    op=ops.get_campaign_operation(campaign_id)
    if not op: raise ValueError('CAMPAIGN_NOT_FOUND')
    now=now or datetime.now(timezone.utc); actions=[]
    for e in ops.list_escalations(campaign_id,open_only=True):
        actions.append({'action_type':e['action_type'],'campaign_id':campaign_id,'reason':e['reason']})
    deadline_precedence=any(x.get('action_type')=='DEADLINE_EXTENSION_REQUIRED' for x in actions)
    final_approved=any(r['approval_type']=='FINAL_PUBLISH_APPROVAL' and r['decision']=='APPROVED' for r in ops.list_approvals(campaign_id))
    if op['status']=='WAITING_FINAL_APPROVAL' and not deadline_precedence and not final_approved:
        updated=datetime.fromisoformat(op['updated_at'])
        if updated.tzinfo is None: updated=updated.replace(tzinfo=timezone.utc)
        if (now-updated).total_seconds()>=86400:
            actions.append({'action_type':'FINAL_APPROVAL_REQUIRED','campaign_id':campaign_id,'reason':'WAITING_24_HOURS'})
    for p in ops.list_channel_plans(campaign_id):
        a=ops.get_latest_channel_approval(campaign_id,p['channel'])
        if a and a['decision']=='HOLD': actions.append({'action_type':'CHANNEL_APPROVAL_REQUIRED','campaign_id':campaign_id,'channel':p['channel']})
    return actions
CampaignDashboardService.phase4b_action_required=_phase4b_action_required

def _build_phase4b_snapshot(self,campaign_id):
    ops=getattr(self,'ops_store',None)
    if ops is None: raise ValueError('PHASE4B_OPS_STORE_REQUIRED')
    campaign=self.store.get_campaign(campaign_id)
    operation=ops.get_campaign_operation(campaign_id)
    if campaign is None or operation is None: raise ValueError('CAMPAIGN_NOT_FOUND')
    return {
        'campaign':campaign,
        'operation':operation,
        'template':ops.get_campaign_template_pin(campaign_id) or {},
        'channel_plans':ops.list_channel_plans(campaign_id),
        'schedules':ops.list_schedules(campaign_id),
        'approvals':ops.list_approvals(campaign_id),
        'escalations':ops.list_escalations(campaign_id),
        'mock_publish_results':ops.list_mock_receipts(campaign_id),
        'summary':ops.get_latest_summary(campaign_id),
        'action_required':self.phase4b_action_required(campaign_id),
        'delivery_policy':{'mode':'MOCK','simulated':True,'external_delivery':'NO_EXTERNAL_DELIVERY'},
    }
CampaignDashboardService.build_phase4b_snapshot=_build_phase4b_snapshot
