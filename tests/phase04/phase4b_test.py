# -*- coding: utf-8 -*-
from __future__ import annotations
import argparse
import json
import os
import tempfile
from datetime import datetime, timedelta, timezone


def _assert_raises(code, fn):
    try:
        fn()
    except ValueError as exc:
        assert str(exc) == code, (str(exc), code)
        return
    raise AssertionError(f'expected {code}')


def test_contracts():
    from src.foundations.campaign_contracts import (
        PHASE4B_CHANNELS, CAMPAIGN_PRIORITIES, CHANNEL_STATES,
        validate_campaign_priority, validate_channel, validate_channel_state,
    )
    assert PHASE4B_CHANNELS == ('WORDPRESS','FACEBOOK','INSTAGRAM','TELEGRAM','YOUTUBE','TIKTOK')
    assert CAMPAIGN_PRIORITIES == ('HIGH','NORMAL','LOW')
    required={'PLANNED','CONTENT_READY','QA_PASS','WAITING_APPROVAL','WAITING_CHANNEL_APPROVAL','APPROVED','HOLD','MOCK_PUBLISHED','BLOCKED','CANCELLED','SUPERSEDED'}
    assert required.issubset(set(CHANNEL_STATES))
    assert validate_campaign_priority('normal') == 'NORMAL'
    assert validate_channel('youtube') == 'YOUTUBE'
    assert validate_channel_state('hold') == 'HOLD'
    _assert_raises('CAMPAIGN_PRIORITY_INVALID', lambda: validate_campaign_priority('CRITICAL'))
    _assert_raises('CAMPAIGN_CHANNEL_INVALID', lambda: validate_channel('LINKEDIN'))
    _assert_raises('CAMPAIGN_CHANNEL_STATE_INVALID', lambda: validate_channel_state('LIVE'))
    print('PHASE4B_CONTRACTS_PASS = True')



def _stores():
    from memory_store import MemoryStore
    from campaign_operations_store import CampaignOperationsStore
    td=tempfile.TemporaryDirectory()
    base=MemoryStore(os.path.join(td.name,'test.db'))
    ops=CampaignOperationsStore(base)
    return td,base,ops


def _campaign(base,cid='CMP-P4B'):
    return base.create_campaign({'campaign_id':cid,'title':'P4B Test','objective':'test','status':'DRAFT','priority':'NORMAL','owner_agent_id':'01','created_by':'CEO','start_at':'2026-08-17T09:00:00+08:00','due_at':'2026-08-31T18:00:00+08:00','metadata':{}})


def test_store():
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1')
        with ops._connect() as conn:
            names={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        required={'marketing_campaign_templates','marketing_campaign_template_versions','marketing_campaign_channel_plans','marketing_campaign_schedules','marketing_campaign_channel_approvals','marketing_campaign_amendments','marketing_campaign_amendment_impacts','marketing_campaign_deadline_extensions'}
        assert required.issubset(names), required-names
        t=ops.create_template('TMP-1','BGC Rental','CEO')
        v1=ops.create_template_version('TMP-1',{'goal':'rent'},'CEO')
        assert ops.get_template_version(v1['template_version_id'])['defaults']['goal']=='rent'
        ops.set_campaign_template_pin('CMP-P4B','TMP-1',v1['template_version_id'])
        v2=ops.create_template_version('TMP-1',{'goal':'rent-v2'},'CEO')
        assert ops.get_campaign_template_pin('CMP-P4B')['template_version_id']==v1['template_version_id']
        cp=ops.upsert_channel_plan('CMP-P4B','FACEBOOK',{'per_week':3},[['11:00','14:00']])
        assert cp['channel']=='FACEBOOK'
        sch=ops.insert_schedule('CMP-P4B','FACEBOOK',None,'2026-08-18T11:00:00+08:00',['11:00','14:00'])
        assert sch['scheduled_at'].endswith('+08:00')
        app=ops.record_channel_approval('CMP-P4B','FACEBOOK','HOLD','CEO','hold')
        assert app['decision']=='HOLD'
        am=ops.create_amendment('CMP-P4B','CEO',{'message':'v2'},'change')
        ops.record_amendment_impact(am['amendment_id'],'TASK','T1',{'affected':True})
        ext=ops.create_deadline_extension('CMP-P4B','2026-08-31T18:00:00+08:00','2026-09-01T18:00:00+08:00',86400,{'reason':'delay'})
        assert ext['minimum_extension_seconds']==86400
        print('PHASE4B_STORE_PASS = True')
    finally:
        td.cleanup()


def test_templates():
    from campaign_template_service import CampaignTemplateService
    td,base,ops=_stores()
    try:
        svc=CampaignTemplateService(ops)
        seeded=svc.seed_default_templates()
        assert len(seeded)==6
        assert {x['title'] for x in seeded}=={'BGC Rental','Sale Promotion','New Listing Launch','Brand Awareness','Lead Generation','Project Promotion'}
        assert all(x['status']=='DRAFT' for x in seeded)
        _assert_raises('TEMPLATE_ACTIVATION_CEO_REQUIRED',lambda:svc.activate(seeded[0]['template_id'],actor_id='01'))
        active=svc.activate(seeded[0]['template_id'],actor_id='CEO')
        assert active['status']=='ACTIVE'
        v1=ops.get_latest_active_version(active['template_id']); assert v1 and v1['version']==1
        v2=svc.create_new_version(active['template_id'],defaults={'goal':'new'},created_by='CEO')
        assert v2['version']==2 and ops.get_template_version(v1['template_version_id'])['version']==1
        _assert_raises('TEMPLATE_FIELD_NOT_EDITABLE',lambda:svc.update_marketing_defaults(active['template_id'],changes={'agent_retry_max':9},actor_id='CEO'))
        edited=svc.update_marketing_defaults(active['template_id'],changes={'goal':'edited','duration_days':10},actor_id='CEO')
        assert edited['version']==3 and edited['defaults']['goal']=='edited' and edited['defaults']['duration_days']==10
        assert svc.inactivate(active['template_id'],actor_id='CEO')['status']=='INACTIVE'
        events=ops.list_template_audit_events(active['template_id'])
        assert {'TEMPLATE_ACTIVATED','TEMPLATE_VERSION_CREATED','TEMPLATE_INACTIVATED'}.issubset({e['event_type'] for e in events})
        print('PHASE4B_TEMPLATE_LIFECYCLE_PASS = True')
    finally: td.cleanup()


def test_template_selection():
    from campaign_template_service import CampaignTemplateService
    from campaign_template_selector import CampaignTemplateSelector
    td,base,ops=_stores()
    try:
        svc=CampaignTemplateService(ops); svc.seed_default_templates()
        bgc=[x for x in svc.list_templates() if x['title']=='BGC Rental'][0]
        svc.activate(bgc['template_id'],actor_id='CEO')
        selector=CampaignTemplateSelector(ops)
        r=selector.recommend(ceo_goal='이번 달 BGC 2BR 임대 문의를 늘리고 싶다')
        assert r['template_id']==bgc['template_id'] and r['template_version_id']
        svc.inactivate(bgc['template_id'],actor_id='CEO')
        r2=selector.recommend(ceo_goal='BGC rental leads')
        assert r2['status']=='TEMPLATE_REQUIRED'
        print('PHASE4B_TEMPLATE_SELECTION_PASS = True')
    finally: td.cleanup()


def test_scheduling():
    from campaign_schedule_service import CampaignScheduleService
    svc=CampaignScheduleService()
    campaign={'campaign_id':'C','start_at':'2026-08-17T09:00:00+08:00','due_at':'2026-08-31T18:00:00+08:00'}
    plans=[{'channel':'FACEBOOK','frequency':{'per_week':3},'windows':[['11:00','14:00']]},{'channel':'TIKTOK','frequency':{'per_week':2},'windows':[['18:00','22:00']]}]
    out=svc.build_schedule(campaign=campaign,channel_plans=plans)
    assert out and all(x['scheduled_at'].endswith('+08:00') for x in out)
    assert all(x['scheduled_at'] <= campaign['due_at'] for x in out)
    assert all(x['timezone']=='Asia/Manila' for x in out)
    fb=[x for x in out if x['channel']=='FACEBOOK']
    assert len(fb)==6
    print('PHASE4B_SCHEDULER_PASS = True')


def test_priority():
    from campaign_priority_service import CampaignPriorityService
    svc=CampaignPriorityService()
    q=datetime(2026,8,17,8,0,tzinfo=timezone.utc); c=q+timedelta(hours=3,minutes=59)
    assert svc.aging_score(queued_at=q,claim_at=c)==3
    assert svc.priority_rank('HIGH') < svc.priority_rank('NORMAL') < svc.priority_rank('LOW')
    assert svc.sort_key(priority='NORMAL',queued_at=q,claim_at=c,sequence=2) < svc.sort_key(priority='NORMAL',queued_at=q+timedelta(hours=1),claim_at=c,sequence=1)
    print('PHASE4B_PRIORITY_AGING_PASS = True')


def test_deadline():
    from campaign_deadline_service import CampaignDeadlineService
    svc=CampaignDeadlineService()
    campaign={'due_at':'2026-08-20T18:00:00+08:00'}
    schedules=[{'scheduled_at':'2026-08-21T18:00:00+08:00'}]
    p=svc.propose_minimum_extension(campaign=campaign,schedules=schedules)
    assert p['minimum_extension_seconds']==86400
    assert p['proposed_end_at']=='2026-08-21T18:00:00+08:00'
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1')
        base.create_campaign_task({'task_id':'DX','campaign_id':'CMP-P4B','title':'unfinished','status':'TODO','priority':'NORMAL','assigned_agent_id':'05','depends_on':[],'input':{},'output':{}}); ops.initialize_task('DX')
        svc2=CampaignDeadlineService(base_store=base,ops_store=ops)
        ext=svc2.create_proposal('CMP-P4B',proposed_end_at='2026-09-02T18:00:00+08:00',reason={'cause':'delay'})
        _assert_raises('DEADLINE_EXTENSION_CEO_REQUIRED',lambda:svc2.approve_extension(ext['extension_id'],approver_id='01'))
        approved=svc2.approve_extension(ext['extension_id'],approver_id='CEO')
        assert base.get_campaign('CMP-P4B')['due_at']=='2026-09-02T18:00:00+08:00' and approved['decision']=='APPROVED'
        assert not [e for e in ops.list_escalations('CMP-P4B',open_only=True) if e['action_type']=='DEADLINE_EXTENSION_REQUIRED']
        ext2=svc2.create_proposal('CMP-P4B',proposed_end_at='2026-09-03T18:00:00+08:00',reason={'cause':'more'})
        svc2.reject_extension(ext2['extension_id'],approver_id='CEO')
        assert base.get_campaign_task('DX')['status']=='CANCELLED'
        assert not [e for e in ops.list_escalations('CMP-P4B',open_only=True) if e['action_type']=='DEADLINE_EXTENSION_REQUIRED']
    finally: td.cleanup()
    print('PHASE4B_DEADLINE_EXTENSION_PASS = True')


def test_amendment():
    from campaign_amendment_service import CampaignAmendmentService
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1')
        base.create_campaign_task({'task_id':'T1','campaign_id':'CMP-P4B','title':'master','status':'DONE','priority':'NORMAL','assigned_agent_id':'05','depends_on':[],'input':{},'output':{'x':1}}); ops.initialize_task('T1')
        base.create_campaign_task({'task_id':'T2','campaign_id':'CMP-P4B','title':'fb','status':'DONE','priority':'NORMAL','assigned_agent_id':'06','depends_on':['T1'],'input':{'phase':'4-B','phase4b_type':'CHANNEL_ADAPTATION:FACEBOOK','channel':'FACEBOOK'},'output':{'x':2}}); ops.initialize_task('T2')
        svc=CampaignAmendmentService(base,ops)
        ops.upsert_channel_plan('CMP-P4B','FACEBOOK',{'per_week':3},[['11:00','14:00']],approved_snapshot=True)
        am=svc.create(campaign_id='CMP-P4B',requested_by='CEO',changes={'channel_plans':{'FACEBOOK':{'frequency':{'per_week':4},'windows':[['18:00','21:00']]}}},reason='change fb')
        strategic=svc.analyze_strategic_impact(am['amendment_id'],analyzer=lambda changes:{'affected_channels':sorted(changes['channel_plans'].keys()),'message':'CMO impact'})
        execution=svc.analyze_execution_impact(am['amendment_id'])
        assert strategic['impact']['affected_channels']==['FACEBOOK'] and execution['impact']['affected_task_ids']==['T2']
        _assert_raises('AMENDMENT_CEO_APPROVAL_REQUIRED',lambda:svc.approve_and_apply(am['amendment_id'],approver_id='01'))
        out=svc.approve_and_apply(am['amendment_id'],approver_id='CEO')
        assert base.get_campaign_task('T1')['status']=='DONE'
        assert ops.get_task_operation('T2')['status']=='SUPERSEDED'
        assert len(out['replanned_task_ids'])==1 and out['replanned_task_ids'][0].startswith('T2-AM')
        replacement=base.get_campaign_task(out['replanned_task_ids'][0]); assert replacement and replacement['input']['supersedes_task_id']=='T2'
        amended_plan=ops.list_channel_plans('CMP-P4B','FACEBOOK')[0]
        assert amended_plan['frequency']['per_week']==4 and amended_plan['windows']==[['18:00','21:00']]
        assert ops.get_latest_channel_approval('CMP-P4B','FACEBOOK')['decision']=='HOLD'
        print('PHASE4B_AMENDMENT_PARTIAL_REPLAN_PASS = True')
    finally: td.cleanup()


def test_channel_plan():
    from src.foundations.campaign_contracts import PHASE4B_CHANNELS
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1')
        ops.upsert_channel_plan('CMP-P4B','FACEBOOK',{'per_week':3},[['11:00','14:00']],approved_snapshot=True)
        plan=ops.list_channel_plans('CMP-P4B')[0]
        assert plan['approved_snapshot'] and plan['frequency']['per_week']==3
        _assert_raises('CHANNEL_PLAN_AMENDMENT_REQUIRED',lambda:ops.upsert_channel_plan('CMP-P4B','FACEBOOK',{'per_week':4},[['11:00','14:00']],approved_snapshot=True))
        _assert_raises('CAMPAIGN_CHANNEL_INVALID',lambda:ops.upsert_channel_plan('CMP-P4B','LINKEDIN',{'per_week':1},[['10:00','11:00']]))
        print('PHASE4B_CHANNEL_PLAN_APPROVAL_PASS = True')
    finally: td.cleanup()


def test_content_dag():
    from campaign_workflow_orchestrator import CampaignWorkflowOrchestrator
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1'); ops.update_campaign_operation_status('CMP-P4B','APPROVED')
        ops.upsert_channel_plan('CMP-P4B','FACEBOOK',{'per_week':3},[['11:00','14:00']],approved_snapshot=True)
        ops.upsert_channel_plan('CMP-P4B','TIKTOK',{'per_week':2},[['18:00','22:00']],approved_snapshot=True)
        orch=CampaignWorkflowOrchestrator(base,lambda a,p:'ok',ops_store=ops)
        tasks=orch.plan_phase4b_content_tasks('CMP-P4B',{'brief_id':'B1'})
        master=[t for t in tasks if t['input'].get('phase4b_type')=='MASTER_CONTENT']; assert len(master)==1
        master_qa=[t for t in tasks if t['input'].get('phase4b_type')=='MASTER_QA']; assert len(master_qa)==1 and master[0]['task_id'] in master_qa[0]['depends_on']
        adaptations=[t for t in tasks if str(t['input'].get('phase4b_type','')).startswith('CHANNEL_ADAPTATION:')]
        assert {t['input']['channel'] for t in adaptations}=={'FACEBOOK','TIKTOK'}
        assert all(master_qa[0]['task_id'] in t['depends_on'] for t in adaptations)
        channel_qa=[t for t in tasks if str(t['input'].get('phase4b_type','')).startswith('CHANNEL_QA:')]
        assert {t['input']['channel'] for t in channel_qa}=={'FACEBOOK','TIKTOK'}
        print('PHASE4B_MASTER_ADAPTATION_DAG_PASS = True')
    finally: td.cleanup()


def test_final_approval():
    from campaign_approval_service import CampaignApprovalService
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1'); ops.update_campaign_operation_status('CMP-P4B','WAITING_FINAL_APPROVAL')
        for ch in ('FACEBOOK','TIKTOK'): ops.upsert_channel_plan('CMP-P4B',ch,{'per_week':1},[['10:00','12:00']],approved_snapshot=True)
        svc=CampaignApprovalService(ops)
        _assert_raises('CAMPAIGN_APPROVAL_CEO_REQUIRED',lambda:svc.final_approve_campaign('CMP-P4B','01',hold_channels=['TIKTOK']))
        out=svc.final_approve_campaign('CMP-P4B','CEO',hold_channels=['TIKTOK'])
        assert ops.get_latest_channel_approval('CMP-P4B','FACEBOOK')['decision']=='APPROVED'
        assert ops.get_latest_channel_approval('CMP-P4B','TIKTOK')['decision']=='HOLD'
        svc.release_channel_hold('CMP-P4B','TIKTOK','CEO',approve=True)
        assert ops.get_latest_channel_approval('CMP-P4B','TIKTOK')['decision']=='APPROVED'
        print('PHASE4B_CHANNEL_HOLD_PASS = True')
    finally: td.cleanup()


def test_mock_publish():
    from campaign_approval_service import CampaignApprovalService
    from campaign_mock_publish_service import CampaignMockPublishService
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1'); ops.update_campaign_operation_status('CMP-P4B','WAITING_FINAL_APPROVAL')
        for ch in ('WORDPRESS','FACEBOOK','INSTAGRAM','TELEGRAM','YOUTUBE','TIKTOK'):
            ops.upsert_channel_plan('CMP-P4B',ch,{'per_week':1},[['10:00','12:00']],approved_snapshot=True)
        approvals=CampaignApprovalService(ops); approvals.final_approve_campaign('CMP-P4B','CEO')
        pub=CampaignMockPublishService(base,ops,approvals)
        results=[]
        for ch in ('WORDPRESS','FACEBOOK','INSTAGRAM','TELEGRAM','YOUTUBE','TIKTOK'):
            ops.update_campaign_operation_status('CMP-P4B','WAITING_FINAL_APPROVAL')
            r=pub.publish('CMP-P4B',channel=ch); results.append(r)
            assert r['external_delivery']=='NO_EXTERNAL_DELIVERY' and r['simulated'] is True and r['network_used'] is False
        assert {r['channel'] for r in results}=={'WORDPRESS','FACEBOOK','INSTAGRAM','TELEGRAM','YOUTUBE','TIKTOK'}
        approvals.final_approve_campaign('CMP-P4B','CEO',hold_channels=['TIKTOK'])
        ops.update_campaign_operation_status('CMP-P4B','WAITING_FINAL_APPROVAL')
        _assert_raises('PHASE4B_CHANNEL_NOT_APPROVED',lambda:pub.publish('CMP-P4B',channel='TIKTOK'))
        print('PHASE4B_SIX_CHANNEL_MOCK_PASS = True')
    finally: td.cleanup()



def test_phase4a_generic_mock_compatibility():
    from campaign_approval_service import CampaignApprovalService
    from campaign_mock_publish_service import CampaignMockPublishService
    td,base,ops=_stores()
    try:
        _campaign(base,'CMP-P4A-COMPAT')
        ops.initialize_campaign('CMP-P4A-COMPAT','legacy goal','legacy-hash')
        ops.update_campaign_operation_status('CMP-P4A-COMPAT','WAITING_FINAL_APPROVAL')
        approvals=CampaignApprovalService(ops)
        approvals.final_approve_campaign('CMP-P4A-COMPAT','CEO')
        pub=CampaignMockPublishService(base,ops,approvals)
        receipt=pub.publish('CMP-P4A-COMPAT',channel='GENERIC')
        assert receipt['channel']=='GENERIC'
        assert receipt['external_delivery']=='NO_EXTERNAL_DELIVERY'
        assert receipt['network_used'] is False
        print('PHASE4B_PHASE4A_GENERIC_COMPAT_PASS = True')
    finally:
        td.cleanup()

def test_pause_resume():
    from campaign_workflow_orchestrator import CampaignWorkflowOrchestrator
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1'); ops.update_campaign_operation_status('CMP-P4B','RUNNING'); base.update_campaign_status('CMP-P4B','ACTIVE')
        orch=CampaignWorkflowOrchestrator(base,lambda a,p:'ok',ops_store=ops)
        ops.upsert_channel_plan('CMP-P4B','FACEBOOK',{'per_week':1},[['11:00','14:00']],approved_snapshot=True)
        ops.insert_schedule('CMP-P4B','FACEBOOK',None,'2026-08-19T11:00:00+08:00',['11:00','14:00'])
        start=datetime(2026,8,18,9,0,tzinfo=timezone(timedelta(hours=8))); end=start+timedelta(hours=8)
        before=base.get_campaign('CMP-P4B')['due_at']
        orch.pause_phase4b('CMP-P4B','CEO',now=start)
        out=orch.resume_phase4b('CMP-P4B','CEO',now=end)
        old=datetime.fromisoformat(before); new=datetime.fromisoformat(base.get_campaign('CMP-P4B')['due_at'])
        assert int((new-old).total_seconds())==28800
        shifted=ops.list_schedules('CMP-P4B')[0]['scheduled_at']
        assert datetime.fromisoformat(shifted).hour==11 and datetime.fromisoformat(shifted).date().isoformat()=='2026-08-20'
        print('PHASE4B_PAUSE_RESCHEDULE_PASS = True')
    finally: td.cleanup()


def test_duplicates():
    from campaign_brief_service import CampaignBriefService
    td,base,ops=_stores()
    try:
        svc=CampaignBriefService(base)
        key=svc.phase4b_idempotency_key({'goal':'BGC rental','region':'BGC','audience':'tenant','product':'2BR','start':'2026-08-17','end':'2026-08-31'})
        assert key==svc.phase4b_idempotency_key({'end':'2026-08-31','product':'2BR','audience':'tenant','region':'BGC','goal':'BGC rental','start':'2026-08-17'})
        _campaign(base,'CMP-A'); ops.initialize_campaign('CMP-A','BGC rental','hash-a'); ops.update_campaign_operation_status('CMP-A','RUNNING')
        sig={'goal':'BGC rental','region':'BGC','audience':'tenant','product':'2BR','start':'2026-08-17','end':'2026-08-31'}
        ops.register_campaign_signature('CMP-A',svc.phase4b_idempotency_key(sig),sig)
        exact=svc.phase4b_duplicate_check(sig,ops_store=ops); assert exact['kind']=='EXACT' and exact['campaign_id']=='CMP-A'
        similar_sig={'goal':'BGC rental leads','region':'BGC','audience':'tenant','product':'2BR','start':'2026-09-01','end':'2026-09-15'}
        similar=svc.phase4b_duplicate_check(similar_sig,ops_store=ops); assert similar['kind']=='SIMILAR' and similar['campaign_id']=='CMP-A'
        _campaign(base,'CMP-B'); ops.initialize_campaign('CMP-B','similar','hash-b')
        conf=ops.create_similarity_confirmation('CMP-B','CMP-A',similar['score']); assert conf['decision']=='PENDING'
        _assert_raises('SIMILAR_CAMPAIGN_CONFIRMATION_CEO_REQUIRED',lambda:ops.decide_similarity_confirmation(conf['confirmation_id'],'APPROVED','01'))
        decided=ops.decide_similarity_confirmation(conf['confirmation_id'],'APPROVED','CEO'); assert decided['decision']=='APPROVED'
        print('PHASE4B_DUPLICATE_GUARD_PASS = True')
    finally: td.cleanup()


def test_actions():
    from campaign_dashboard_service import CampaignDashboardService
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1'); ops.update_campaign_operation_status('CMP-P4B','WAITING_FINAL_APPROVAL')
        with ops._connect() as conn:
            old=(datetime.now(timezone.utc)-timedelta(hours=25)).isoformat(); conn.execute('UPDATE marketing_campaign_operations SET updated_at=? WHERE campaign_id=?',(old,'CMP-P4B')); conn.commit()
        svc=CampaignDashboardService(base); svc.ops_store=ops
        acts=svc.phase4b_action_required('CMP-P4B',now=datetime.now(timezone.utc))
        assert any(x['action_type']=='FINAL_APPROVAL_REQUIRED' for x in acts)
        ops.add_escalation('CMP-P4B','CAMPAIGN_END_RISK','DEADLINE_EXTENSION_REQUIRED')
        acts2=svc.phase4b_action_required('CMP-P4B',now=datetime.now(timezone.utc))
        assert any(x['action_type']=='DEADLINE_EXTENSION_REQUIRED' for x in acts2)
        assert not any(x['action_type']=='FINAL_APPROVAL_REQUIRED' for x in acts2)
        print('PHASE4B_ACTION_REQUIRED_PASS = True')
    finally: td.cleanup()


def test_summary():
    from campaign_summary_service import CampaignSummaryService
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1')
        t=ops.create_template('TMP-1','BGC Rental','CEO'); v=ops.create_template_version('TMP-1',{'goal':'rent'},'CEO'); ops.set_campaign_template_pin('CMP-P4B','TMP-1',v['template_version_id'])
        ops.upsert_channel_plan('CMP-P4B','FACEBOOK',{'per_week':3},[['11:00','14:00']],approved_snapshot=True)
        svc=CampaignSummaryService(base,ops); out=svc.generate('CMP-P4B','COMPLETED')
        assert out['template']['template_version_id']==v['template_version_id'] and out['channel_plans'][0]['channel']=='FACEBOOK'
        latest=ops.get_latest_summary('CMP-P4B'); assert latest['template']['template_version_id']==v['template_version_id'] and latest['channel_plans'][0]['channel']=='FACEBOOK'
        assert out['performance_interpretation'] is None and out['next_campaign_recommendation'] is None
        print('PHASE4B_OPERATIONAL_SUMMARY_PASS = True')
    finally: td.cleanup()


def test_queue_priority():
    from campaign_queue_service import CampaignQueueService
    td,base,ops=_stores()
    try:
        for cid,pri in [('CLOW','LOW'),('CNORM','NORMAL'),('CHIGH','HIGH')]:
            base.create_campaign({'campaign_id':cid,'title':cid,'objective':'x','status':'DRAFT','priority':pri,'owner_agent_id':'01','created_by':'CEO','metadata':{}}); ops.initialize_campaign(cid,cid,'h'+cid); ops.update_campaign_operation_status(cid,'RUNNING')
            tid=cid+'-T'; base.create_campaign_task({'task_id':tid,'campaign_id':cid,'title':'t','status':'TODO','priority':pri,'assigned_agent_id':'05','depends_on':[],'input':{},'output':{}}); ops.initialize_task(tid)
        q=CampaignQueueService(ops,max_concurrency=3)
        q.enqueue('CLOW-T'); q.enqueue('CNORM-T'); q.enqueue('CHIGH-T')
        now=datetime(2026,8,17,12,0,tzinfo=timezone.utc)
        with ops._connect() as conn:
            conn.execute("UPDATE marketing_campaign_queue SET created_at=? WHERE task_id='CLOW-T'",((now-timedelta(hours=5)).isoformat(),)); conn.execute("UPDATE marketing_campaign_queue SET created_at=? WHERE task_id='CNORM-T'",((now-timedelta(hours=2)).isoformat(),)); conn.commit()
        first=q.claim_next('W1',now=now)
        assert first['task_id']=='CHIGH-T'
        second=q.claim_next('W2',now=now)
        assert second['task_id']=='CNORM-T'
        third=q.claim_next('W3',now=now)
        assert third['task_id']=='CLOW-T'
        assert q.claim_next('W4',now=now) is None
        print('PHASE4B_QUEUE_PRIORITY_PASS = True')
    finally: td.cleanup()


def test_qa():
    from campaign_qa_service import CampaignQaService
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1')
        for tid,ptype,ch in [('M','MASTER_CONTENT',None),('F','CHANNEL_ADAPTATION:FACEBOOK','FACEBOOK')]:
            base.create_campaign_task({'task_id':tid,'campaign_id':'CMP-P4B','title':tid,'status':'DONE','priority':'NORMAL','assigned_agent_id':'09','depends_on':[],'input':{'phase4b_type':ptype,'channel':ch} if ch else {'phase4b_type':ptype},'output':{}}); ops.initialize_task(tid)
        svc=CampaignQaService(base,ops,None)
        r=svc.record_phase4b_qa('CMP-P4B',scope='MASTER',decision='REVISE',task_id='M',reason='fix'); assert r['revision_count']==1
        r=svc.record_phase4b_qa('CMP-P4B',scope='MASTER',decision='REVISE',task_id='M',reason='fix'); assert r['revision_count']==2
        r=svc.record_phase4b_qa('CMP-P4B',scope='MASTER',decision='REVISE',task_id='M',reason='fix'); assert r['escalated'] is True
        # Channel block is localized and does not rewrite campaign to FAILED.
        ops.update_campaign_operation_status('CMP-P4B','RUNNING')
        r=svc.record_phase4b_qa('CMP-P4B',scope='CHANNEL',channel='FACEBOOK',decision='BLOCK',task_id='F',reason='bad'); assert r['channel']=='FACEBOOK' and r['escalated'] is True
        assert ops.get_latest_channel_approval('CMP-P4B','FACEBOOK')['decision']=='HOLD'
        print('PHASE4B_MASTER_CHANNEL_QA_PASS = True')
    finally: td.cleanup()


def test_api_source():
    text=open('api.py',encoding='utf-8').read()
    required=['/api/phase4b/templates','/api/phase4b/templates/<template_id>/<action>','/api/phase4b/templates/<template_id>/versions','/api/phase4b/campaigns/<campaign_id>/final-approve','/api/phase4b/campaigns/<campaign_id>/channel/<channel>/<action>','/api/phase4b/campaigns/<campaign_id>/actions']
    assert all(x in text for x in required)
    assert 'force-qa-pass' not in text.lower() and 'force-complete' not in text.lower()
    assert 'TEMPLATE_FIELD_NOT_EDITABLE' in open('campaign_template_service.py',encoding='utf-8').read()
    print('PHASE4B_API_SOURCE_PASS = True')


def test_ui():
    html=open('workspace.html',encoding='utf-8').read(); js=open('workspace.js',encoding='utf-8').read()
    for token in ['Campaign Templates','Action Required','YOUTUBE','TIKTOK','MOCK','SIMULATED','NO_EXTERNAL_DELIVERY','Channel HOLD','Deadline Extension','Amendment']:
        assert token in html, token
    assert '/api/phase4b/templates' in js and '/api/phase4b/action-required' in js
    print('PHASE4B_UI_PASS = True')


def test_no_external_delivery():
    import pathlib,re
    files=['campaign_template_service.py','campaign_template_selector.py','campaign_schedule_service.py','campaign_priority_service.py','campaign_deadline_service.py','campaign_amendment_service.py']
    forbidden=['import requests','import httpx','from requests','from httpx','api.telegram.org','graph.facebook.com','youtube.googleapis.com','tiktok.com']
    for f in files:
        text=pathlib.Path(f).read_text(encoding='utf-8').lower()
        for token in forbidden: assert token not in text, (f,token)
    text=pathlib.Path('campaign_mock_publish_service.py').read_text(encoding='utf-8')
    assert 'NO_EXTERNAL_DELIVERY' in text and "{'YOUTUBE','TIKTOK'}" in text
    print('PHASE4B_NO_EXTERNAL_DELIVERY_PASS = True')


def test_runtime():
    from campaign_approval_service import CampaignApprovalService
    from campaign_automation_runtime import CampaignAutomationRuntime
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1'); ops.update_campaign_operation_status('CMP-P4B','WAITING_FINAL_APPROVAL')
        ops.upsert_channel_plan('CMP-P4B','YOUTUBE',{'per_week':1},[['09:00','18:00']],approved_snapshot=True)
        approvals=CampaignApprovalService(ops); approvals.final_approve_campaign('CMP-P4B','CEO')
        due=datetime.now(timezone.utc)-timedelta(minutes=1)
        ops.insert_schedule('CMP-P4B','YOUTUBE',None,due.isoformat(),['09:00','18:00'])
        runtime=CampaignAutomationRuntime(base,ops,agent_executor=None)
        out=runtime.tick(now=datetime.now(timezone.utc))
        assert out['mock_published']==1
        assert ops.list_mock_receipts('CMP-P4B')[0]['channel']=='YOUTUBE'
        life=open('connectors/runtime_lifecycle.py',encoding='utf-8').read()
        assert 'start_phase4b_campaign_scheduler' in life and 'stop_phase4b_campaign_scheduler' in life
        print('PHASE4B_RUNTIME_PASS = True')
    finally: td.cleanup()


def test_e2e():
    from campaign_workflow_orchestrator import CampaignWorkflowOrchestrator
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1'); ops.update_campaign_operation_status('CMP-P4B','APPROVED')
        for ch in ('FACEBOOK','TIKTOK'): ops.upsert_channel_plan('CMP-P4B',ch,{'per_week':1},[['09:00','18:00']],approved_snapshot=True)
        def agent(aid,prompt):
            if str(aid).zfill(2)=='09': return {'decision':'PASS','reason':'ok'}
            return {'content':'ok'}
        orch=CampaignWorkflowOrchestrator(base,agent,ops_store=ops)
        orch.plan_phase4b_content_tasks('CMP-P4B',{'brief_id':'B1'})
        orch.start_phase4a('CMP-P4B')
        for _ in range(8):
            orch.run_phase4a_available('CMP-P4B',max_tasks=3)
            if ops.get_campaign_operation('CMP-P4B')['status']!='RUNNING': break
        assert ops.get_campaign_operation('CMP-P4B')['status']=='WAITING_FINAL_APPROVAL'
        assert all(t['status']=='DONE' for t in base.list_campaign_tasks('CMP-P4B'))
        from campaign_approval_service import CampaignApprovalService
        from campaign_automation_runtime import CampaignAutomationRuntime
        approvals=CampaignApprovalService(ops); approvals.final_approve_campaign('CMP-P4B','CEO',hold_channels=['TIKTOK'])
        due=datetime.now(timezone.utc)-timedelta(minutes=1)
        ops.insert_schedule('CMP-P4B','FACEBOOK',None,due.isoformat(),['09:00','18:00'])
        ops.insert_schedule('CMP-P4B','TIKTOK',None,due.isoformat(),['09:00','18:00'])
        runtime=CampaignAutomationRuntime(base,ops,agent_executor=None)
        first=runtime.tick(now=datetime.now(timezone.utc)); assert first['mock_published']==1
        assert {r['channel'] for r in ops.list_mock_receipts('CMP-P4B')}=={'FACEBOOK'}
        approvals.release_channel_hold('CMP-P4B','TIKTOK','CEO',approve=True)
        second=runtime.tick(now=datetime.now(timezone.utc)); assert second['mock_published']==1
        assert {r['channel'] for r in ops.list_mock_receipts('CMP-P4B')}=={'FACEBOOK','TIKTOK'}
        assert ops.get_campaign_operation('CMP-P4B')['status']=='COMPLETED'
        assert ops.get_latest_summary('CMP-P4B')['final_status']=='COMPLETED'
        print('PHASE4B_E2E_WORKFLOW_PASS = True')
    finally: td.cleanup()


def test_dashboard():
    from campaign_dashboard_service import CampaignDashboardService
    td,base,ops=_stores()
    try:
        _campaign(base); ops.initialize_campaign('CMP-P4B','goal','hash1')
        ops.upsert_channel_plan('CMP-P4B','FACEBOOK',{'per_week':2},[['11:00','14:00']],approved_snapshot=True)
        svc=CampaignDashboardService(base); svc.ops_store=ops
        snap=svc.build_phase4b_snapshot('CMP-P4B')
        assert snap['operation']['campaign_id']=='CMP-P4B'
        assert snap['channel_plans'][0]['channel']=='FACEBOOK'
        assert snap['delivery_policy']=={'mode':'MOCK','simulated':True,'external_delivery':'NO_EXTERNAL_DELIVERY'}
        print('PHASE4B_DASHBOARD_PASS = True')
    finally: td.cleanup()

def main():
    p=argparse.ArgumentParser(); p.add_argument('--section',default='all'); a=p.parse_args()
    sections={'contracts':test_contracts,'store':test_store,'templates':test_templates,'template_selection':test_template_selection,'scheduling':test_scheduling,'priority':test_priority,'deadline':test_deadline,'amendment':test_amendment,'channel_plan':test_channel_plan,'content_dag':test_content_dag,'final_approval':test_final_approval,'mock_publish':test_mock_publish,'phase4a_compat':test_phase4a_generic_mock_compatibility,'pause_resume':test_pause_resume,'duplicates':test_duplicates,'actions':test_actions,'summary':test_summary,'queue_priority':test_queue_priority,'qa':test_qa,'api_source':test_api_source,'ui':test_ui,'no_external':test_no_external_delivery,'runtime':test_runtime,'e2e':test_e2e,'dashboard':test_dashboard}
    if a.section!='all':
        sections[a.section](); return
    for fn in sections.values(): fn()
    print('PHASE4B_AUTOMATED_CAMPAIGN_OPERATION_PASS = True')

if __name__=='__main__': main()
