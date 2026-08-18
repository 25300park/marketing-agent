# -*- coding: utf-8 -*-
from __future__ import annotations
from datetime import datetime, timezone

from campaign_approval_service import CampaignApprovalService
from campaign_mock_publish_service import CampaignMockPublishService
from campaign_queue_service import CampaignQueueService


class CampaignAutomationRuntime:
    """One deterministic Phase 4-B automation tick.

    External channel delivery remains disabled: publishing is delegated only to
    CampaignMockPublishService, which produces NO_EXTERNAL_DELIVERY receipts.
    """

    def __init__(self, base_store, ops_store, agent_executor=None):
        self.base_store = base_store
        self.ops_store = ops_store
        self.agent_executor = agent_executor

    @staticmethod
    def _dt(value):
        dt = datetime.fromisoformat(str(value))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt

    def tick(self, now=None):
        now = now or datetime.now(timezone.utc)
        queue = CampaignQueueService(self.ops_store, max_concurrency=3)
        recovered = queue.recover_expired(now=now)

        executed = 0
        if self.agent_executor is not None:
            from campaign_workflow_orchestrator import CampaignWorkflowOrchestrator
            orch = CampaignWorkflowOrchestrator(
                self.base_store,
                self.agent_executor,
                ops_store=self.ops_store,
            )
            with self.ops_store._connect() as conn:
                rows = conn.execute(
                    "SELECT campaign_id,status FROM marketing_campaign_operations "
                    "WHERE status IN ('PLANNED','RUNNING') ORDER BY created_at"
                ).fetchall()
            for row in rows:
                campaign_id = row['campaign_id']
                if row['status'] == 'PLANNED':
                    try:
                        orch.start_phase4a(campaign_id)
                    except ValueError:
                        continue
                result = orch.run_phase4a_available(campaign_id, max_tasks=3)
                executed += int(result.get('executed', 0))

        approvals = CampaignApprovalService(self.ops_store)
        publisher = CampaignMockPublishService(
            self.base_store,
            self.ops_store,
            approvals,
        )
        mock_published = 0
        with self.ops_store._connect() as conn:
            schedules = conn.execute(
                "SELECT * FROM marketing_campaign_schedules "
                "WHERE status='SCHEDULED' ORDER BY scheduled_at,schedule_id"
            ).fetchall()
        for row in schedules:
            scheduled_at = self._dt(row['scheduled_at'])
            compare_now = now
            if compare_now.tzinfo is None:
                compare_now = compare_now.replace(tzinfo=timezone.utc)
            if scheduled_at > compare_now.astimezone(scheduled_at.tzinfo):
                continue
            campaign_id = row['campaign_id']
            channel = row['channel']
            latest = self.ops_store.get_latest_channel_approval(campaign_id, channel)
            if not latest or latest.get('decision') != 'APPROVED':
                continue
            if not approvals.has_current_approval(campaign_id, 'FINAL_PUBLISH_APPROVAL'):
                continue
            op = self.ops_store.get_campaign_operation(campaign_id)
            if not op or op.get('status') not in {'WAITING_FINAL_APPROVAL', 'PUBLISHING'}:
                continue
            receipt = publisher.publish(campaign_id, channel=channel, execution_mode='NO_NETWORK')
            with self.ops_store._connect() as conn:
                conn.execute(
                    "UPDATE marketing_campaign_schedules SET status='MOCK_PUBLISHED',reason=?,updated_at=? WHERE schedule_id=?",
                    (str(receipt.get('provider_reference','')), self.ops_store._now(), row['schedule_id']),
                )
                conn.commit()
            mock_published += 1

        completed_campaigns=[]
        with self.ops_store._connect() as conn:
            campaign_rows=conn.execute("SELECT DISTINCT campaign_id FROM marketing_campaign_schedules").fetchall()
        for cr in campaign_rows:
            cid=cr['campaign_id']
            op=self.ops_store.get_campaign_operation(cid)
            if not op or op.get('status')!='PUBLISHING':
                continue
            schedules=self.ops_store.list_schedules(cid)
            if schedules and all(s.get('status')=='MOCK_PUBLISHED' for s in schedules):
                from campaign_summary_service import CampaignSummaryService
                if self.ops_store.get_latest_summary(cid) is None:
                    CampaignSummaryService(self.base_store,self.ops_store).generate(cid,'COMPLETED')
                completed_campaigns.append(cid)

        return {
            'ok': True,
            'recovered': len(recovered),
            'agent_tasks_executed': executed,
            'mock_published': mock_published,
            'completed_campaigns': completed_campaigns,
            'external_delivery': 'NO_EXTERNAL_DELIVERY',
        }
    def intelligence_tick(self):
        """Build Phase 5-1 simulated intelligence for newly completed campaigns.

        This is analysis-only and never mutates Phase 4 campaign authority.
        FAILED intelligence is not auto-retried; explicit reaggregation/simulation
        remains available through the Phase 5-1 service/API.
        """
        from marketing_metric_store import MarketingMetricStore
        from marketing_intelligence_service import MarketingIntelligenceService
        metric_store = MarketingMetricStore(self.base_store)
        service = MarketingIntelligenceService(
            self.base_store, metric_store, self.ops_store
        )
        with self.ops_store._connect() as conn:
            rows = conn.execute(
                "SELECT DISTINCT o.campaign_id FROM marketing_campaign_operations o "
                "JOIN marketing_campaign_channel_plans p ON p.campaign_id=o.campaign_id "
                "WHERE o.status='COMPLETED' AND p.approved_snapshot=1 ORDER BY o.created_at"
            ).fetchall()
        processed=[]
        skipped=[]
        failed=[]
        for row in rows:
            campaign_id=row['campaign_id']
            state=metric_store.get_state(campaign_id).get('state','NOT_READY')
            if state in {'AVAILABLE','FAILED'}:
                skipped.append(campaign_id)
                continue
            try:
                service.simulate_and_build(campaign_id)
                processed.append(campaign_id)
            except Exception as exc:
                failed.append({'campaign_id':campaign_id,'error':type(exc).__name__})
        return {
            'ok': not failed,
            'processed_campaigns': processed,
            'skipped_campaigns': skipped,
            'failed_campaigns': failed,
            'performance_mode': 'SIMULATED',
            'external_delivery': 'NO_EXTERNAL_DELIVERY',
        }


    def performance_tick(self):
        """Build Phase 5-2 analysis for Phase 5-1 AVAILABLE campaigns only."""
        from marketing_metric_store import MarketingMetricStore
        from campaign_performance_store import CampaignPerformanceStore
        from campaign_performance_service import CampaignPerformanceService
        metrics=MarketingMetricStore(self.base_store)
        performance=CampaignPerformanceStore(self.base_store)
        service=CampaignPerformanceService(self.base_store,metrics,performance,self.ops_store)
        with metrics._connect() as conn:
            rows=conn.execute("SELECT campaign_id FROM marketing_intelligence_state WHERE state='AVAILABLE' ORDER BY updated_at,campaign_id").fetchall()
        processed=[]; skipped=[]; failed=[]
        for row in rows:
            campaign_id=row['campaign_id']; state=performance.get_state(campaign_id).get('state','NOT_READY')
            if state in {'AVAILABLE','FAILED'}: skipped.append(campaign_id); continue
            try: service.analyze_campaign(campaign_id); processed.append(campaign_id)
            except Exception as exc: failed.append({'campaign_id':campaign_id,'error':type(exc).__name__})
        return {'ok':not failed,'processed_campaigns':processed,'skipped_campaigns':skipped,'failed_campaigns':failed,'performance_mode':'SIMULATED','external_delivery':'NO_EXTERNAL_DELIVERY'}


    def channel_intelligence_tick(self):
        """Build Phase 5-3 Channel Intelligence for Phase 5-2 AVAILABLE campaigns."""
        from marketing_metric_store import MarketingMetricStore
        from campaign_performance_store import CampaignPerformanceStore
        from channel_intelligence_store import ChannelIntelligenceStore
        from channel_intelligence_service import ChannelIntelligenceService, derive_channel_aggregate_state
        metrics=MarketingMetricStore(self.base_store)
        performance=CampaignPerformanceStore(self.base_store)
        channels=ChannelIntelligenceStore(self.base_store)
        service=ChannelIntelligenceService(self.base_store,metrics,performance,channels,self.ops_store)
        with performance._connect() as conn:
            rows=conn.execute("SELECT campaign_id FROM campaign_performance_state WHERE state='AVAILABLE' ORDER BY updated_at,campaign_id").fetchall()
        processed=[]; skipped=[]; failed=[]; partial=[]
        for row in rows:
            campaign_id=row['campaign_id']
            existing=derive_channel_aggregate_state(channels.list_channel_states(campaign_id))
            if existing in {'AVAILABLE','PARTIAL','FAILED'}:
                skipped.append(campaign_id); continue
            try:
                result=service.analyze_campaign_channels(campaign_id)
                if result.get('state')=='PARTIAL': partial.append(campaign_id)
                elif result.get('state')=='FAILED': failed.append({'campaign_id':campaign_id,'error':'CHANNEL_ANALYSIS_FAILED'})
                else: processed.append(campaign_id)
            except Exception as exc:
                failed.append({'campaign_id':campaign_id,'error':type(exc).__name__})
        return {'ok':not failed,'processed_campaigns':processed,'partial_campaigns':partial,'skipped_campaigns':skipped,'failed_campaigns':failed,'performance_mode':'SIMULATED','external_delivery':'NO_EXTERNAL_DELIVERY'}

    def content_intelligence_tick(self):
        """Build Phase 5-4 Content Intelligence after eligible Phase 5-3 Channel Intelligence."""
        from marketing_metric_store import MarketingMetricStore
        from campaign_performance_store import CampaignPerformanceStore
        from channel_intelligence_store import ChannelIntelligenceStore
        from channel_intelligence_service import derive_channel_aggregate_state
        from content_intelligence_store import ContentIntelligenceStore
        from content_intelligence_service import ContentIntelligenceService,derive_content_aggregate_state
        metrics=MarketingMetricStore(self.base_store); performance=CampaignPerformanceStore(self.base_store); channels=ChannelIntelligenceStore(self.base_store); contents=ContentIntelligenceStore(self.base_store)
        service=ContentIntelligenceService(self.base_store,metrics,performance,channels,contents,self.ops_store)
        with performance._connect() as conn: rows=conn.execute("SELECT campaign_id FROM campaign_performance_state WHERE state='AVAILABLE' ORDER BY updated_at,campaign_id").fetchall()
        processed=[]; partial=[]; skipped=[]; failed=[]
        for row in rows:
            cid=row['campaign_id']; upstream=derive_channel_aggregate_state(channels.list_channel_states(cid)); existing=derive_content_aggregate_state(contents.list_content_states(cid))
            if upstream not in {'AVAILABLE','PARTIAL'} or existing in {'AVAILABLE','PARTIAL','FAILED'}: skipped.append(cid); continue
            try:
                result=service.analyze_campaign_contents(cid)
                if result['state']=='PARTIAL':partial.append(cid)
                elif result['state']=='FAILED':failed.append({'campaign_id':cid,'error':'CONTENT_ANALYSIS_FAILED'})
                else:processed.append(cid)
            except Exception as exc:failed.append({'campaign_id':cid,'error':type(exc).__name__})
        return {'ok':not failed,'processed_campaigns':processed,'partial_campaigns':partial,'skipped_campaigns':skipped,'failed_campaigns':failed,'performance_mode':'SIMULATED','external_delivery':'NO_EXTERNAL_DELIVERY'}

    def lead_conversion_intelligence_tick(self):
        """Build Phase 5-5 aggregate funnel intelligence; no CRM or external delivery."""
        from marketing_metric_store import MarketingMetricStore
        from campaign_performance_store import CampaignPerformanceStore
        from channel_intelligence_store import ChannelIntelligenceStore
        from content_intelligence_store import ContentIntelligenceStore
        from content_intelligence_service import derive_content_aggregate_state
        from lead_conversion_store import LeadConversionStore
        from lead_conversion_service import LeadConversionService,derive_funnel_aggregate_state
        metrics=MarketingMetricStore(self.base_store); performance=CampaignPerformanceStore(self.base_store); channels=ChannelIntelligenceStore(self.base_store); contents=ContentIntelligenceStore(self.base_store); funnels=LeadConversionStore(self.base_store)
        service=LeadConversionService(self.base_store,metrics,performance,channels,contents,funnels,self.ops_store)
        with performance._connect() as conn: rows=conn.execute("SELECT campaign_id FROM campaign_performance_state WHERE state='AVAILABLE' ORDER BY updated_at,campaign_id").fetchall()
        processed=[];partial=[];skipped=[];failed=[]
        for row in rows:
            cid=row['campaign_id']; upstream=derive_content_aggregate_state(contents.list_content_states(cid)); existing=derive_funnel_aggregate_state(funnels.list_scope_states(cid))
            if upstream not in {'AVAILABLE','PARTIAL'} or existing in {'AVAILABLE','PARTIAL','FAILED'}: skipped.append(cid); continue
            try:
                result=service.analyze_campaign_funnel_scopes(cid)
                if result['state']=='PARTIAL':partial.append(cid)
                elif result['state']=='FAILED':failed.append({'campaign_id':cid,'error':'FUNNEL_ANALYSIS_FAILED'})
                else:processed.append(cid)
            except Exception as exc:failed.append({'campaign_id':cid,'error':type(exc).__name__})
        return {'ok':not failed,'processed_campaigns':processed,'partial_campaigns':partial,'skipped_campaigns':skipped,'failed_campaigns':failed,'performance_mode':'SIMULATED','external_delivery':'NO_EXTERNAL_DELIVERY'}

    def cost_roi_intelligence_tick(self):
        """Build Phase 5-6 simulated aggregate Cost & ROI intelligence; no budget mutation."""
        from marketing_metric_store import MarketingMetricStore
        from campaign_performance_store import CampaignPerformanceStore
        from channel_intelligence_store import ChannelIntelligenceStore
        from content_intelligence_store import ContentIntelligenceStore
        from lead_conversion_store import LeadConversionStore
        from lead_conversion_service import derive_funnel_aggregate_state
        from cost_roi_store import CostROIStore
        from cost_roi_service import CostROIService,derive_cost_roi_aggregate_state
        metrics=MarketingMetricStore(self.base_store);performance=CampaignPerformanceStore(self.base_store);channels=ChannelIntelligenceStore(self.base_store);contents=ContentIntelligenceStore(self.base_store);funnels=LeadConversionStore(self.base_store);costs=CostROIStore(self.base_store)
        service=CostROIService(self.base_store,metrics,performance,channels,contents,funnels,costs,self.ops_store)
        with performance._connect() as conn:rows=conn.execute("SELECT campaign_id FROM campaign_performance_state WHERE state='AVAILABLE' ORDER BY updated_at,campaign_id").fetchall()
        processed=[];partial=[];skipped=[];failed=[]
        for row in rows:
            cid=row['campaign_id'];upstream=derive_funnel_aggregate_state(funnels.list_scope_states(cid));existing=derive_cost_roi_aggregate_state(costs.list_scope_states(cid))
            if upstream not in {'AVAILABLE','PARTIAL'} or existing in {'AVAILABLE','PARTIAL','FAILED'}:skipped.append(cid);continue
            try:
                result=service.analyze_campaign_cost_roi_scopes(cid)
                if result['state']=='PARTIAL':partial.append(cid)
                elif result['state']=='FAILED':failed.append({'campaign_id':cid,'error':'COST_ROI_ANALYSIS_FAILED'})
                else:processed.append(cid)
            except Exception as exc:failed.append({'campaign_id':cid,'error':type(exc).__name__})
        return {'ok':not failed,'processed_campaigns':processed,'partial_campaigns':partial,'skipped_campaigns':skipped,'failed_campaigns':failed,'performance_mode':'SIMULATED','external_delivery':'NO_EXTERNAL_DELIVERY'}


    def recommendation_intelligence_tick(self):
        """Build Phase 5-7 deterministic advisory recommendations. No optimization authority."""
        from campaign_performance_store import CampaignPerformanceStore
        from channel_intelligence_store import ChannelIntelligenceStore
        from content_intelligence_store import ContentIntelligenceStore
        from lead_conversion_store import LeadConversionStore
        from cost_roi_store import CostROIStore
        from recommendation_store import RecommendationStore
        from recommendation_service import RecommendationService
        performance=CampaignPerformanceStore(self.base_store);channels=ChannelIntelligenceStore(self.base_store);contents=ContentIntelligenceStore(self.base_store);funnels=LeadConversionStore(self.base_store);costs=CostROIStore(self.base_store);recs=RecommendationStore(self.base_store)
        service=RecommendationService(self.base_store,recs,performance,channels,contents,funnels,costs)
        with performance._connect() as conn:
            rows=conn.execute("SELECT campaign_id FROM campaign_performance_state WHERE state='AVAILABLE' ORDER BY updated_at,campaign_id").fetchall()
        processed=[];skipped=[];failed=[]
        for row in rows:
            cid=row['campaign_id'];state=recs.get_analysis_state(cid).get('state','NOT_READY')
            if state in {'AVAILABLE','PARTIAL','FAILED'}:skipped.append(cid);continue
            try:service.analyze_campaign_recommendations(cid);processed.append(cid)
            except Exception as exc:failed.append({'campaign_id':cid,'error':type(exc).__name__})
        return {'ok':not failed,'processed_campaigns':processed,'skipped_campaigns':skipped,'failed_campaigns':failed,'performance_mode':'SIMULATED','advisory':'ADVISORY ONLY','optimization':'NO AUTOMATIC OPTIMIZATION','external_delivery':'NO_EXTERNAL_DELIVERY'}

    def governed_optimization_tick(self):
        """Phase 5-8 may prepare internal proposals/previews only; never approve, execute, verify, or rollback."""
        from recommendation_store import RecommendationStore
        from optimization_store import OptimizationStore
        from optimization_service import OptimizationService
        recs=RecommendationStore(self.base_store);opts=OptimizationStore(self.base_store);service=OptimizationService(self.base_store,opts,recs)
        prepared=[];skipped=[];failed=[]
        with recs._connect() as conn:
            campaigns=conn.execute("SELECT campaign_id FROM marketing_recommendation_analysis_state WHERE state IN ('AVAILABLE','PARTIAL') ORDER BY updated_at,campaign_id").fetchall()
        for row in campaigns:
            cid=row['campaign_id']
            existing_by_rec={x['recommendation_id'] for x in opts.list_states(cid)}
            current=recs.list_current(cid)
            for item in current:
                rid=item['recommendation_id']
                if rid in existing_by_rec or item.get('status') not in {'READY_FOR_REVIEW','ACKNOWLEDGED'}:continue
                try:
                    proposal=service.create_optimization_proposal(rid,requested_by='SYSTEM',requested_role='SYSTEM')
                    service.build_impact_preview(proposal['optimization_id'])
                    prepared.append(proposal['optimization_id'])
                except ValueError as exc:
                    if str(exc) in {'UNSUPPORTED_ACTION','RECOMMENDATION_EXPIRED','RECOMMENDATION_SUPERSEDED','RECOMMENDATION_DISMISSED'}:skipped.append(rid)
                    else:failed.append({'recommendation_id':rid,'error':str(exc)})
                except Exception as exc:failed.append({'recommendation_id':rid,'error':type(exc).__name__})
        return {'ok':not failed,'prepared_optimizations':prepared,'skipped_recommendations':skipped,'failed_recommendations':failed,'execution_mode':'INTERNAL_ONLY','human_approval':'REQUIRED','automatic_execution':False,'external_optimization':'BLOCKED','external_delivery':'NO_EXTERNAL_DELIVERY'}

    def intelligence_dashboard_tick(self):
        """Phase 5-9 refreshes read-only executive projections; it never approves or executes actions."""
        from intelligence_dashboard_store import IntelligenceDashboardStore
        from intelligence_dashboard_service import IntelligenceDashboardService
        service=IntelligenceDashboardService(self.base_store,IntelligenceDashboardStore(self.base_store))
        try:
            dashboard=service.refresh_intelligence_dashboard(actor='SYSTEM')
            return {'ok':True,'dashboard_state':dashboard['dashboard_state'],'attention_count':len(dashboard['attention_required']),'automatic_actions':'NO AUTOMATIC ACTIONS','external_delivery':'NO_EXTERNAL_DELIVERY'}
        except Exception as exc:
            return {'ok':False,'error':type(exc).__name__,'automatic_actions':'NO AUTOMATIC ACTIONS','external_delivery':'NO_EXTERNAL_DELIVERY'}
