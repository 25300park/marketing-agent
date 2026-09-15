# -*- coding: utf-8 -*-
import tempfile
from pathlib import Path


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, '= True')


def test_contracts():
    from src.foundations.campaign_contracts import CampaignStatus, TaskOperationStatus, calculate_campaign_progress
    require(CampaignStatus.WAITING_APPROVAL == 'WAITING_APPROVAL', 'PHASE4A_CONTRACT_CAMPAIGN_STATUS_PASS')
    require(TaskOperationStatus.RETRY_WAIT == 'RETRY_WAIT', 'PHASE4A_CONTRACT_TASK_STATUS_PASS')
    require(calculate_campaign_progress({'brief':1,'planning':1,'production':1,'qa':1,'final_approval':1,'mock_publish':1}) == 100.0, 'PHASE4A_PROGRESS_100_PASS')


if __name__ == '__main__':
    test_contracts()


def test_phase4_store_and_approval_queue():
    from memory_store import MemoryStore
    from campaign_operations_store import CampaignOperationsStore
    from campaign_approval_service import CampaignApprovalService
    from campaign_queue_service import CampaignQueueService
    from datetime import datetime, timezone, timedelta

    with tempfile.TemporaryDirectory() as td:
        db = str(Path(td) / 'phase4a.db')
        base = MemoryStore(db)
        base.create_campaign({
            'campaign_id':'P4A-C1','title':'P4A','objective':'Obj','status':'DRAFT','priority':'NORMAL'
        })
        base.create_campaign_task({
            'task_id':'P4A-T1','campaign_id':'P4A-C1','title':'Strategy','assigned_agent_id':'02','status':'TODO'
        })
        ops = CampaignOperationsStore(base)
        ops.initialize_campaign('P4A-C1', instruction='BGC rental campaign', instruction_hash='hash1')
        state = ops.get_campaign_operation('P4A-C1')
        require(state['status'] == 'WAITING_APPROVAL', 'PHASE4A_OPS_CAMPAIGN_INIT_PASS')
        event = ops.append_audit_event('P4A-C1','BRIEF_STRUCTURED','AGENT','01', {'brief_id':'B1'})
        require(ops.list_audit_events('P4A-C1')[-1]['event_type'] == 'BRIEF_STRUCTURED', 'PHASE4A_AUDIT_APPEND_PASS')

        approvals = CampaignApprovalService(ops)
        try:
            approvals.approve_brief('P4A-C1', '09')
        except ValueError as exc:
            require('CEO_REQUIRED' in str(exc), 'PHASE4A_APPROVAL_AUTH_PASS')
        else:
            raise AssertionError('non CEO must fail')
        approvals.approve_brief('P4A-C1', 'CEO')
        require(ops.get_campaign_operation('P4A-C1')['status'] == 'APPROVED', 'PHASE4A_BRIEF_APPROVAL_PASS')

        ops.initialize_task('P4A-T1', task_version=1)
        q = CampaignQueueService(ops)
        q.enqueue('P4A-T1')
        now = datetime.now(timezone.utc)
        claim = q.claim_next('worker-1', now=now, lease_seconds=1)
        require(claim['task_id'] == 'P4A-T1' and claim['status'] == 'CLAIMED', 'PHASE4A_QUEUE_CLAIM_PASS')
        recovered = q.recover_expired(now=now + timedelta(seconds=2))
        require(recovered and recovered[0]['status'] == 'RETRY_WAIT', 'PHASE4A_QUEUE_RECOVERY_PASS')
        ops.close()


if __name__ == '__main__':
    test_phase4_store_and_approval_queue()


def test_phase4_brief_idempotency_and_planning():
    from memory_store import MemoryStore
    from campaign_operations_store import CampaignOperationsStore
    from campaign_brief_service import CampaignBriefService
    from campaign_workflow_orchestrator import CampaignWorkflowOrchestrator
    from campaign_approval_service import CampaignApprovalService

    with tempfile.TemporaryDirectory() as td:
        base=MemoryStore(str(Path(td)/'brief.db'))
        ops=CampaignOperationsStore(base)
        fake_cmo=lambda instruction: {
            'title':'BGC Rental August','objective':'Generate rental leads',
            'target_audience':{'segment':'Korean tenants'},'key_message':'Verified BGC rentals',
            'channels':['INSTAGRAM','BLOG'],'recommended_agent_ids':['02','03','05','06'],
            'priority':'NORMAL'
        }
        service=CampaignBriefService(base)
        created=service.create_from_ceo_instruction('BGC 임대 매물을 홍보해줘', fake_cmo, ops_store=ops)
        duplicate=service.create_from_ceo_instruction('  BGC 임대 매물을 홍보해줘  ', fake_cmo, ops_store=ops)
        require(created['campaign']['campaign_id']==duplicate['campaign']['campaign_id'], 'PHASE4A_CAMPAIGN_IDEMPOTENCY_PASS')
        require(created['brief']['status']=='READY', 'PHASE4A_CMO_STRUCTURED_BRIEF_PASS')
        approvals=CampaignApprovalService(ops); approvals.approve_brief(created['campaign']['campaign_id'],'CEO')
        orch=CampaignWorkflowOrchestrator(base, lambda aid,prompt: {'ok':True,'agent_id':aid}, ops_store=ops)
        planned=orch.plan_phase4a_tasks(created['campaign']['campaign_id'], created['brief'])
        agents={t['assigned_agent_id'] for t in planned}
        require({'02','03','05','06','09'}.issubset(agents), 'PHASE4A_CONDITIONAL_TASK_PLAN_PASS')
        require(ops.get_campaign_operation(created['campaign']['campaign_id'])['status']=='PLANNED', 'PHASE4A_PLANNED_STATE_PASS')


if __name__ == '__main__':
    test_phase4_brief_idempotency_and_planning()


def _make_phase4_runtime(db_path, executor):
    from memory_store import MemoryStore
    from campaign_operations_store import CampaignOperationsStore
    from campaign_brief_service import CampaignBriefService
    from campaign_approval_service import CampaignApprovalService
    from campaign_workflow_orchestrator import CampaignWorkflowOrchestrator
    base=MemoryStore(db_path); ops=CampaignOperationsStore(base)
    brief_service=CampaignBriefService(base)
    fake_cmo=lambda instruction:{'title':'Run','objective':'Lead gen','target_audience':{'segment':'tenant'},'key_message':'BGC','channels':['FACEBOOK'],'recommended_agent_ids':['02','03','05','06'],'priority':'NORMAL'}
    made=brief_service.create_from_ceo_instruction('BGC campaign',fake_cmo,ops_store=ops)
    approvals=CampaignApprovalService(ops); approvals.approve_brief(made['campaign']['campaign_id'],'CEO')
    orch=CampaignWorkflowOrchestrator(base,executor,ops_store=ops)
    orch.plan_phase4a_tasks(made['campaign']['campaign_id'],made['brief'])
    return base,ops,approvals,orch,made


def test_phase4_execution_retry_and_qa():
    from campaign_qa_service import CampaignQaService
    with tempfile.TemporaryDirectory() as td:
        calls={}
        def executor(aid,prompt):
            calls[aid]=calls.get(aid,0)+1
            if aid=='02' and calls[aid]==1: raise RuntimeError('temporary')
            if aid=='09': return {'decision':'REVISE','reason':'copy needs revision','responsible_task_keys':['06']}
            return {'result':f'ok-{aid}'}
        base,ops,approvals,orch,made=_make_phase4_runtime(str(Path(td)/'exec.db'),executor)
        cid=made['campaign']['campaign_id']
        orch.start_phase4a(cid)
        first=orch.run_phase4a_available(cid)
        require(calls.get('02')==1 and ops.get_task_operation(f'{cid}-A02')['status']=='RETRY_WAIT','PHASE4A_AGENT_RETRY_WAIT_PASS')
        second=orch.run_phase4a_available(cid)
        require(calls.get('02')==2,'PHASE4A_AGENT_RETRY_ONCE_PASS')
        # drive until QA result is available
        for _ in range(10): orch.run_phase4a_available(cid)
        qa=CampaignQaService(base,ops,orch)
        outcome=qa.process_latest(cid)
        require(outcome['decision']=='REVISE' and ops.get_task_operation(f'{cid}-A06')['revision_count']==1,'PHASE4A_QA_REVISE_PASS')


if __name__ == '__main__':
    test_phase4_execution_retry_and_qa()


def test_phase4_final_approval_mock_publish_summary_dashboard():
    from campaign_mock_publish_service import CampaignMockPublishService
    from campaign_summary_service import CampaignSummaryService
    from campaign_dashboard_service import CampaignDashboardService
    with tempfile.TemporaryDirectory() as td:
        def executor(aid,prompt):
            if aid=='09': return {'decision':'PASS','reason':'ok','responsible_task_keys':[]}
            return {'result':f'ok-{aid}'}
        base,ops,approvals,orch,made=_make_phase4_runtime(str(Path(td)/'final.db'),executor)
        cid=made['campaign']['campaign_id']; orch.start_phase4a(cid)
        for _ in range(10): orch.run_phase4a_available(cid)
        from campaign_qa_service import CampaignQaService
        qa=CampaignQaService(base,ops,orch); qa.process_latest(cid)
        publisher=CampaignMockPublishService(base,ops,approvals)
        try:
            publisher.publish(cid, channel='FACEBOOK', execution_mode='LIVE')
        except ValueError as exc:
            require(str(exc)=='PHASE4A_LIVE_PUBLISH_DISABLED','PHASE4A_LIVE_DISABLED_PASS')
        else: raise AssertionError('live must be blocked')
        try:
            publisher.publish(cid, channel='FACEBOOK')
        except ValueError as exc:
            require(str(exc)=='PHASE4A_FINAL_APPROVAL_REQUIRED','PHASE4A_FINAL_GATE_PASS')
        approvals.approve_final_publish(cid,'CEO')
        receipt=publisher.publish(cid,channel='FACEBOOK')
        require(receipt['delivery_status']=='MOCK_CONFIRMED' and receipt['network_used'] is False and receipt['external_delivery']=='NO_EXTERNAL_DELIVERY','PHASE4A_MOCK_PUBLISH_PASS')
        summary=CampaignSummaryService(base,ops).generate(cid,final_status='COMPLETED')
        require(summary['final_status']=='COMPLETED' and 'roi' not in str(summary).lower(),'PHASE4A_SUMMARY_PASS')
        dash=CampaignDashboardService(base).build_phase4a_snapshot(cid,ops_store=ops)
        require(dash['mock_publish']['external_delivery']=='NO_EXTERNAL_DELIVERY' and dash['summary'] is not None,'PHASE4A_DASHBOARD_READ_MODEL_PASS')


def test_phase4_pause_resume_cancel():
    with tempfile.TemporaryDirectory() as td:
        base,ops,approvals,orch,made=_make_phase4_runtime(str(Path(td)/'control.db'),lambda aid,prompt:{'result':'ok'})
        cid=made['campaign']['campaign_id']; orch.start_phase4a(cid)
        orch.pause_phase4a(cid,'CEO')
        require(ops.get_campaign_operation(cid)['status']=='PAUSED','PHASE4A_PAUSE_PASS')
        require(orch.run_phase4a_available(cid)['executed']==0,'PHASE4A_PAUSE_BLOCKS_CLAIM_PASS')
        orch.resume_phase4a(cid,'CEO')
        require(ops.get_campaign_operation(cid)['status']=='RUNNING','PHASE4A_RESUME_PASS')
        orch.cancel_phase4a(cid,'CEO')
        require(ops.get_campaign_operation(cid)['status']=='CANCELLED','PHASE4A_CANCEL_PASS')


if __name__ == '__main__':
    test_phase4_final_approval_mock_publish_summary_dashboard()
    test_phase4_pause_resume_cancel()


def test_phase4_api_and_ui_contracts():
    import api as api_module
    from memory_store import MemoryStore
    with tempfile.TemporaryDirectory() as td:
        store=MemoryStore(str(Path(td)/'api.db'))
        original_store=api_module.memory_store
        original_chat=api_module.bridge.chat_with_agent
        try:
            api_module.memory_store=store
            api_module.bridge.chat_with_agent=lambda aid,prompt:{'title':'API','objective':'Lead gen','target_audience':{'segment':'tenant'},'key_message':'BGC','channels':['GENERIC'],'recommended_agent_ids':['02','03','05','06'],'priority':'NORMAL'}
            client=api_module.app.test_client()
            r=client.post('/api/phase4a/campaigns',json={'instruction':'BGC API campaign'}); body=r.get_json()
            require(r.status_code==200 and body['ok'] is True,'PHASE4A_API_CREATE_PASS')
            cid=body['campaign']['campaign_id']
            r=client.post(f'/api/phase4a/campaigns/{cid}/brief-approve',json={})
            require(r.status_code==200 and r.get_json()['ok'] is True,'PHASE4A_API_BRIEF_APPROVAL_PASS')
            r=client.get(f'/api/phase4a/campaigns/{cid}/operations')
            require(r.status_code==200 and r.get_json()['operations']['mock_publish']['external_delivery']=='NO_EXTERNAL_DELIVERY','PHASE4A_API_OPERATIONS_PASS')
        finally:
            api_module.memory_store=original_store; api_module.bridge.chat_with_agent=original_chat
    html=Path('workspace.html').read_text(encoding='utf-8')
    js=Path('workspace.js').read_text(encoding='utf-8').lower()
    require('NO_EXTERNAL_DELIVERY' in html and 'phase4a-operations' in html,'PHASE4A_UI_MOCK_LABEL_PASS')
    require('force qa pass' not in js and 'force complete' not in js,'PHASE4A_UI_NO_FORCE_BYPASS_PASS')


def test_phase4a_full_e2e():
    from campaign_qa_service import CampaignQaService
    from campaign_mock_publish_service import CampaignMockPublishService
    from campaign_summary_service import CampaignSummaryService
    with tempfile.TemporaryDirectory() as td:
        calls={'09':0}
        def executor(aid,prompt):
            if aid=='09':
                calls['09']+=1
                if calls['09']==1: return {'decision':'REVISE','reason':'revise copy','responsible_task_keys':['06']}
                return {'decision':'PASS','reason':'approved','responsible_task_keys':[]}
            return {'result':f'ok-{aid}'}
        base,ops,approvals,orch,made=_make_phase4_runtime(str(Path(td)/'e2e.db'),executor)
        cid=made['campaign']['campaign_id']; orch.start_phase4a(cid)
        for _ in range(10): orch.run_phase4a_available(cid)
        qa=CampaignQaService(base,ops,orch); first=qa.process_latest(cid)
        require(first['decision']=='REVISE' and first['revision_count']==1,'PHASE4A_E2E_REVISION_PASS')
        for _ in range(10): orch.run_phase4a_available(cid)
        second=qa.process_latest(cid)
        require(second['decision']=='PASS','PHASE4A_E2E_QA_PASS')
        approvals.approve_final_publish(cid,'CEO')
        receipt=CampaignMockPublishService(base,ops,approvals).publish(cid,channel='GENERIC')
        summary=CampaignSummaryService(base,ops).generate(cid,'COMPLETED')
        require(receipt['delivery_status']=='MOCK_CONFIRMED' and summary['final_status']=='COMPLETED','PHASE4A_E2E_COMPLETED_PASS')
        events=[e['event_type'] for e in ops.list_audit_events(cid)]
        require('BRIEF_APPROVED' in events and 'QA_REVISE' in events and 'QA_PASS' in events and 'FINAL_APPROVED' in events and 'MOCK_PUBLISH_CONFIRMED' in events and 'SUMMARY_CREATED' in events,'PHASE4A_E2E_AUDIT_PASS')


def test_phase4a_source_safety():
    phase4_files=['src/foundations/campaign_contracts.py','campaign_operations_store.py','campaign_queue_service.py','campaign_agent_execution_service.py','campaign_qa_service.py','campaign_mock_publish_service.py','campaign_summary_service.py']
    forbidden=['import requests','import httpx','import aiohttp','urllib.request','import socket','from socket']
    text='\n'.join(Path(f).read_text(encoding='utf-8').lower() for f in phase4_files)
    require(not any(token in text for token in forbidden),'PHASE4A_NO_NETWORK_SOURCE_PASS')


if __name__ == '__main__':
    test_phase4_api_and_ui_contracts()
    test_phase4a_full_e2e()
    test_phase4a_source_safety()
    print('PHASE4A_SEMI_AUTONOMOUS_MARKETING_OPERATION_PASS = True')
