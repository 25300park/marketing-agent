# -*- coding: utf-8 -*-
"""
Phase 2-B
Campaign Agent Workflow Orchestrator

This module coordinates campaign tasks without weakening any Phase 1
approval/publisher controls. Agent execution is injected so tests can use
deterministic fake executors and production can use GeminiAgentBridge.
"""

from __future__ import annotations

from datetime import datetime, timezone, timedelta


VALID_AGENT_IDS = {
    "01", "02", "03", "04", "05",
    "06", "07", "08", "09", "10",
}

PRIORITY_ORDER = {
    "CRITICAL": 0,
    "HIGH": 1,
    "NORMAL": 2,
    "LOW": 3,
}


class CampaignWorkflowOrchestrator:
    def __init__(self, store, agent_executor):
        self.store = store
        self.agent_executor = agent_executor

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def _campaign_or_raise(self, campaign_id):
        campaign = self.store.get_campaign(campaign_id)
        if campaign is None:
            raise ValueError("CAMPAIGN_NOT_FOUND")
        return campaign

    def _task_map(self, campaign_id):
        tasks = self.store.list_campaign_tasks(campaign_id)
        return {
            item["task_id"]: item
            for item in tasks
        }

    def _dependency_states(self, task, task_map):
        states = []
        for dependency_id in task.get("depends_on", []):
            dependency = task_map.get(dependency_id)
            if dependency is None:
                raise ValueError("TASK_DEPENDENCY_NOT_FOUND")
            states.append(
                {
                    "task_id": dependency_id,
                    "status": dependency.get("status"),
                }
            )
        return states

    def refresh_campaign(self, campaign_id):
        campaign = self._campaign_or_raise(campaign_id)
        tasks = self.store.list_campaign_tasks(campaign_id)

        if campaign.get("status") in {
            "COMPLETED",
            "CANCELLED",
        }:
            return self.get_snapshot(campaign_id)

        task_map = {
            item["task_id"]: item
            for item in tasks
        }

        changed = []

        for task in tasks:
            if task.get("status") != "TODO":
                continue

            dependency_states = self._dependency_states(
                task,
                task_map,
            )

            if any(
                item["status"] in {
                    "BLOCKED",
                    "CANCELLED",
                }
                for item in dependency_states
            ):
                blocked = self.store.update_campaign_task_status(
                    task["task_id"],
                    "BLOCKED",
                    output={
                        "workflow_reason":
                            "DEPENDENCY_NOT_COMPLETABLE",
                        "dependencies":
                            dependency_states,
                        "updated_at":
                            self._now(),
                    },
                )
                changed.append(blocked["task_id"])
                continue

            if all(
                item["status"] == "DONE"
                for item in dependency_states
            ):
                ready = self.store.update_campaign_task_status(
                    task["task_id"],
                    "READY",
                )
                changed.append(ready["task_id"])

        snapshot = self.get_snapshot(campaign_id)
        snapshot["changed_task_ids"] = changed
        return snapshot

    def start_campaign(self, campaign_id):
        campaign = self._campaign_or_raise(campaign_id)

        if campaign.get("status") == "CANCELLED":
            raise ValueError("CAMPAIGN_CANCELLED")

        if campaign.get("status") == "COMPLETED":
            return self.get_snapshot(campaign_id)

        tasks = self.store.list_campaign_tasks(campaign_id)
        if not tasks:
            raise ValueError("CAMPAIGN_HAS_NO_TASKS")

        self.store.update_campaign_status(
            campaign_id,
            "ACTIVE",
        )

        return self.refresh_campaign(campaign_id)

    def get_snapshot(self, campaign_id):
        campaign = self._campaign_or_raise(campaign_id)
        tasks = self.store.list_campaign_tasks(campaign_id)

        counts = {}
        for task in tasks:
            status = task.get("status", "UNKNOWN")
            counts[status] = counts.get(status, 0) + 1

        runnable = [
            task["task_id"]
            for task in tasks
            if task.get("status") == "READY"
        ]

        if tasks and all(
            task.get("status") == "DONE"
            for task in tasks
        ):
            workflow_state = "COMPLETED"
        elif any(
            task.get("status") == "IN_PROGRESS"
            for task in tasks
        ):
            workflow_state = "RUNNING"
        elif runnable:
            workflow_state = "READY"
        elif any(
            task.get("status") == "BLOCKED"
            for task in tasks
        ):
            workflow_state = "BLOCKED"
        else:
            workflow_state = "WAITING"

        return {
            "campaign":
                campaign,
            "workflow_state":
                workflow_state,
            "task_count":
                len(tasks),
            "status_counts":
                counts,
            "runnable_task_ids":
                runnable,
            "tasks":
                tasks,
        }

    def _select_next_ready_task(self, campaign_id):
        tasks = self.store.list_campaign_tasks(campaign_id)

        ready = [
            task
            for task in tasks
            if task.get("status") == "READY"
        ]

        if not ready:
            return None

        ready.sort(
            key=lambda task: (
                PRIORITY_ORDER.get(
                    task.get("priority", "NORMAL"),
                    PRIORITY_ORDER["NORMAL"],
                ),
                str(task.get("created_at", "")),
                str(task.get("task_id", "")),
            )
        )

        return ready[0]

    def _build_agent_prompt(self, campaign, task, task_map):
        dependencies = []

        for dependency_id in task.get("depends_on", []):
            dependency = task_map.get(dependency_id)
            if dependency is None:
                continue
            dependencies.append(
                {
                    "task_id":
                        dependency_id,
                    "title":
                        dependency.get("title"),
                    "output":
                        dependency.get("output", {}),
                }
            )

        return (
            "=== [MRHOMES Campaign Workflow Task] ===\n"
            f"Campaign ID: {campaign.get('campaign_id')}\n"
            f"Campaign Title: {campaign.get('title')}\n"
            f"Campaign Objective: {campaign.get('objective')}\n"
            f"Task ID: {task.get('task_id')}\n"
            f"Task Title: {task.get('title')}\n"
            f"Task Description: {task.get('description')}\n"
            f"Task Input: {task.get('input', {})}\n"
            f"Dependency Outputs: {dependencies}\n\n"
            "Complete only this assigned task. "
            "Do not invent unverified market facts. "
            "Return a work result that can be handed to the next agent."
        )

    def run_next(self, campaign_id):
        campaign = self._campaign_or_raise(campaign_id)

        if campaign.get("status") != "ACTIVE":
            raise ValueError("CAMPAIGN_NOT_ACTIVE")

        self.refresh_campaign(campaign_id)

        task = self._select_next_ready_task(campaign_id)

        if task is None:
            snapshot = self.get_snapshot(campaign_id)
            if (
                snapshot["task_count"] > 0
                and
                snapshot["status_counts"].get(
                    "DONE",
                    0,
                )
                == snapshot["task_count"]
            ):
                self.store.update_campaign_status(
                    campaign_id,
                    "COMPLETED",
                )
                snapshot = self.get_snapshot(
                    campaign_id
                )

            return {
                "ok": True,
                "executed": False,
                "reason": "NO_READY_TASK",
                "snapshot": snapshot,
            }

        agent_id = str(
            task.get(
                "assigned_agent_id",
                "",
            )
        ).strip()

        if not agent_id:
            blocked = self.store.update_campaign_task_status(
                task["task_id"],
                "BLOCKED",
                output={
                    "workflow_reason":
                        "TASK_AGENT_REQUIRED",
                    "updated_at":
                        self._now(),
                },
            )
            return {
                "ok": False,
                "executed": False,
                "reason": "TASK_AGENT_REQUIRED",
                "task": blocked,
                "snapshot":
                    self.get_snapshot(
                        campaign_id
                    ),
            }

        if agent_id not in VALID_AGENT_IDS:
            blocked = self.store.update_campaign_task_status(
                task["task_id"],
                "BLOCKED",
                output={
                    "workflow_reason":
                        "TASK_AGENT_INVALID",
                    "agent_id":
                        agent_id,
                    "updated_at":
                        self._now(),
                },
            )
            return {
                "ok": False,
                "executed": False,
                "reason": "TASK_AGENT_INVALID",
                "task": blocked,
                "snapshot":
                    self.get_snapshot(
                        campaign_id
                    ),
            }

        task_map = self._task_map(campaign_id)
        prompt = self._build_agent_prompt(
            campaign,
            task,
            task_map,
        )

        self.store.update_campaign_task_status(
            task["task_id"],
            "IN_PROGRESS",
        )

        try:
            response = self.agent_executor(
                agent_id,
                prompt,
            )

            if response is None:
                raise RuntimeError(
                    "AGENT_EXECUTION_EMPTY_RESPONSE"
                )

            completed = (
                self.store
                .update_campaign_task_status(
                    task["task_id"],
                    "DONE",
                    output={
                        "agent_id":
                            agent_id,
                        "response":
                            str(response),
                        "executed_at":
                            self._now(),
                    },
                )
            )

        except Exception as exc:
            blocked = (
                self.store
                .update_campaign_task_status(
                    task["task_id"],
                    "BLOCKED",
                    output={
                        "workflow_reason":
                            "AGENT_EXECUTION_FAILED",
                        "agent_id":
                            agent_id,
                        "error":
                            str(exc),
                        "failed_at":
                            self._now(),
                    },
                )
            )

            return {
                "ok": False,
                "executed": True,
                "reason":
                    "AGENT_EXECUTION_FAILED",
                "task":
                    blocked,
                "snapshot":
                    self.get_snapshot(
                        campaign_id
                    ),
            }

        snapshot = self.refresh_campaign(
            campaign_id
        )

        if (
            snapshot["task_count"] > 0
            and
            snapshot["status_counts"].get(
                "DONE",
                0,
            )
            == snapshot["task_count"]
        ):
            self.store.update_campaign_status(
                campaign_id,
                "COMPLETED",
            )
            snapshot = self.get_snapshot(
                campaign_id
            )

        return {
            "ok": True,
            "executed": True,
            "task": completed,
            "snapshot": snapshot,
        }

    def run_until_wait(self, campaign_id, max_steps=20):
        max_steps = max(
            1,
            min(
                int(max_steps),
                100,
            ),
        )

        executions = []

        for _ in range(max_steps):
            result = self.run_next(
                campaign_id
            )
            executions.append(result)

            if not result.get("executed"):
                break

            if not result.get("ok"):
                break

            if (
                result.get(
                    "snapshot",
                    {}
                ).get(
                    "workflow_state"
                )
                == "COMPLETED"
            ):
                break

        return {
            "ok": all(
                item.get("ok")
                for item in executions
            ),
            "execution_count":
                sum(
                    1
                    for item in executions
                    if item.get("executed")
                ),
            "executions":
                executions,
            "snapshot":
                self.get_snapshot(
                    campaign_id
                ),
        }

# Phase 4-A deterministic orchestration extensions ---------------------
def _phase4a_plan_tasks(self, campaign_id, brief):
    if getattr(self, 'ops_store', None) is None:
        raise ValueError('PHASE4A_OPS_STORE_REQUIRED')
    op = self.ops_store.get_campaign_operation(campaign_id)
    if op is None or op.get('status') != 'APPROVED':
        raise ValueError('PHASE4A_BRIEF_APPROVAL_REQUIRED')
    constraints = brief.get('constraints') or {}
    recommended = [str(x).zfill(2) for x in constraints.get('recommended_agent_ids', [])]
    ordered = []
    for aid in ['02','03','04','05','06','07','08']:
        if aid in recommended:
            ordered.append(aid)
    if not ordered:
        ordered = ['02','03','05','06']
    specs = []
    # Strategy and data are parallel roots when selected.
    root_ids = []
    for aid in ordered:
        if aid in {'02','03'}:
            tid=f'{campaign_id}-A{aid}'
            specs.append((tid,aid,[]))
            root_ids.append(tid)
    prior = list(root_ids)
    for aid in ordered:
        if aid in {'02','03'}:
            continue
        tid=f'{campaign_id}-A{aid}'
        specs.append((tid,aid,list(prior)))
        prior=[tid]
    qa_id=f'{campaign_id}-A09'
    specs.append((qa_id,'09',list(prior or root_ids)))
    created=[]
    for tid,aid,deps in specs:
        existing=self.store.get_campaign_task(tid)
        if existing is None:
            existing=self.store.create_campaign_task({
                'task_id':tid,'campaign_id':campaign_id,
                'title':f'Phase4A Agent {aid} Task',
                'description':'Execute approved Phase 4-A campaign work',
                'assigned_agent_id':aid,'status':'TODO','priority':self._campaign_or_raise(campaign_id).get('priority','NORMAL'),
                'depends_on':deps,
                'input':{'brief_id':brief.get('brief_id'),'phase':'4-A'},
            })
        self.ops_store.initialize_task(tid,task_version=1)
        self.ops_store.append_audit_event(campaign_id,'TASK_PLANNED','SYSTEM','ORCHESTRATOR',{'task_id':tid,'agent_id':aid},task_id=tid)
        created.append(existing)
    self.ops_store.update_campaign_operation_status(campaign_id,'PLANNED')
    return created

_original_campaign_orchestrator_init = CampaignWorkflowOrchestrator.__init__
def _phase4a_init(self, store, agent_executor, ops_store=None):
    _original_campaign_orchestrator_init(self, store, agent_executor)
    self.ops_store = ops_store
CampaignWorkflowOrchestrator.__init__ = _phase4a_init
CampaignWorkflowOrchestrator.plan_phase4a_tasks = _phase4a_plan_tasks

def _phase4a_start(self,campaign_id):
    if getattr(self,'ops_store',None) is None: raise ValueError('PHASE4A_OPS_STORE_REQUIRED')
    op=self.ops_store.get_campaign_operation(campaign_id)
    if op is None or op.get('status')!='PLANNED': raise ValueError('PHASE4A_CAMPAIGN_NOT_PLANNED')
    self.store.update_campaign_status(campaign_id,'ACTIVE')
    self.ops_store.update_campaign_operation_status(campaign_id,'RUNNING')
    self.refresh_campaign(campaign_id)
    self.ops_store.append_audit_event(campaign_id,'CAMPAIGN_STARTED','SYSTEM','ORCHESTRATOR',{})
    return self.get_snapshot(campaign_id)


def _phase4a_run_available(self,campaign_id,max_tasks=3):
    from campaign_queue_service import CampaignQueueService
    from campaign_agent_execution_service import CampaignAgentExecutionService
    if getattr(self,'ops_store',None) is None: raise ValueError('PHASE4A_OPS_STORE_REQUIRED')
    op=self.ops_store.get_campaign_operation(campaign_id)
    if op is None or op.get('status') not in {'RUNNING','PLANNED'}: return {'executed':0,'status':op.get('status') if op else None}
    if self.store.get_campaign(campaign_id).get('status')!='ACTIVE': self.store.update_campaign_status(campaign_id,'ACTIVE')
    self.refresh_campaign(campaign_id)
    tasks=self.store.list_campaign_tasks(campaign_id)
    queue=CampaignQueueService(self.ops_store,max_concurrency=3)
    # Re-arm a single permitted retry.
    for task in tasks:
        top=self.ops_store.get_task_operation(task['task_id'])
        if top and top['status']=='RETRY_WAIT':
            self.store.update_campaign_task_status(task['task_id'],'READY')
            queue.enqueue(task['task_id'])
        elif task.get('status')=='READY' and top and top['status'] in {'PLANNED','QUEUED','REVISING'}:
            queue.enqueue(task['task_id'])
    service=CampaignAgentExecutionService(self.store,self.ops_store,self.agent_executor)
    executed=0; results=[]
    while executed < min(int(max_tasks),3):
        claim=queue.claim_next('PHASE4A-WORKER')
        if claim is None: break
        task=self.store.get_campaign_task(claim['task_id'])
        self.store.update_campaign_task_status(task['task_id'],'IN_PROGRESS')
        self.ops_store.update_task_operation(task['task_id'],status='RUNNING')
        self.ops_store.append_audit_event(campaign_id,'TASK_CLAIMED','SYSTEM','ORCHESTRATOR',{'queue_id':claim['queue_id']},task_id=task['task_id'])
        try:
            outcome=service.execute(campaign_id,task)
        except Exception as exc:
            failed=queue.fail(claim['queue_id'],'AGENT_EXECUTION_FAILED')
            if failed['status']=='RETRY_WAIT':
                self.store.update_campaign_task_status(task['task_id'],'READY',output={'workflow_reason':'AGENT_EXECUTION_RETRY_WAIT','error':str(exc)})
                self.ops_store.append_audit_event(campaign_id,'TASK_RETRIED','SYSTEM','ORCHESTRATOR',{'retry_count':1},task_id=task['task_id'])
            else:
                self.store.update_campaign_task_status(task['task_id'],'BLOCKED',output={'workflow_reason':'AGENT_EXECUTION_FAILED','error':str(exc)})
                self.ops_store.update_campaign_operation_status(campaign_id,'ESCALATED')
                self.ops_store.add_escalation(campaign_id,'AGENT_RETRY_EXHAUSTED','EXECUTION_FAILURE_REVIEW',task_id=task['task_id'])
            results.append({'task_id':task['task_id'],'ok':False,'error':str(exc)})
            executed += 1
            # Retry is deliberately deferred to a later orchestrator tick.
            # This preserves asynchronous retry semantics and prevents a
            # transient failure from consuming the entire worker batch.
            break
        self.store.update_campaign_task_status(task['task_id'],'DONE',output={'agent_id':task.get('assigned_agent_id'),'structured_result':outcome['result'],'result_ref':outcome['result_ref']})
        queue.complete(claim['queue_id'],outcome['result_ref'])
        input_data=task.get('input') or {}
        if input_data.get('qa_scope'):
            from campaign_qa_service import CampaignQaService
            qa_result=outcome.get('result') or {}
            decision=str(qa_result.get('decision','')).upper()
            reason=str(qa_result.get('reason',''))
            CampaignQaService(self.store,self.ops_store,self).record_phase4b_qa(
                campaign_id,scope=input_data.get('qa_scope'),decision=decision,
                task_id=task['task_id'],reason=reason,channel=input_data.get('channel')
            )
        self.ops_store.append_audit_event(campaign_id,'TASK_COMPLETED','AGENT',task.get('assigned_agent_id',''),{'result_ref':outcome['result_ref']},task_id=task['task_id'])
        results.append({'task_id':task['task_id'],'ok':True,'result':outcome['result']})
        executed += 1
        self.refresh_campaign(campaign_id)
    # Phase 4-B final-approval gate: all required work is terminal, while
    # channel-level QA blocks are allowed to remain localized as HOLD.
    current_tasks=self.store.list_campaign_tasks(campaign_id)
    phase4b_tasks=[t for t in current_tasks if str((t.get('input') or {}).get('phase','')).upper()=='4-B']
    if phase4b_tasks and self.ops_store.get_campaign_operation(campaign_id).get('status')=='RUNNING':
        master_blocked=any((t.get('input') or {}).get('qa_scope')=='MASTER' and t.get('status')=='BLOCKED' for t in phase4b_tasks)
        terminal=True
        for t in phase4b_tasks:
            qa_scope=(t.get('input') or {}).get('qa_scope')
            if t.get('status')=='DONE':
                continue
            if qa_scope=='CHANNEL' and t.get('status')=='BLOCKED':
                continue
            terminal=False; break
        if terminal and not master_blocked:
            self.ops_store.update_campaign_operation_status(campaign_id,'WAITING_FINAL_APPROVAL')
            self.ops_store.append_audit_event(campaign_id,'FINAL_APPROVAL_REQUIRED','SYSTEM','ORCHESTRATOR',{})
    return {'executed':executed,'results':results,'snapshot':self.get_snapshot(campaign_id)}

CampaignWorkflowOrchestrator.start_phase4a = _phase4a_start
CampaignWorkflowOrchestrator.run_phase4a_available = _phase4a_run_available

def _phase4a_pause(self,campaign_id,actor_id):
    if str(actor_id).upper()!='CEO': raise ValueError('CAMPAIGN_CONTROL_CEO_REQUIRED')
    op=self.ops_store.get_campaign_operation(campaign_id)
    if op is None or op.get('status') not in {'RUNNING','PLANNED'}: raise ValueError('CAMPAIGN_PAUSE_INVALID_STATE')
    with self.ops_store._connect() as conn:
        conn.execute("UPDATE marketing_campaign_operations SET status='PAUSED',paused_at=?,updated_at=? WHERE campaign_id=?",(self.ops_store._now(),self.ops_store._now(),campaign_id)); conn.commit()
    self.store.update_campaign_status(campaign_id,'PAUSED')
    self.ops_store.append_audit_event(campaign_id,'CAMPAIGN_PAUSED','CEO',actor_id,{})
    return self.ops_store.get_campaign_operation(campaign_id)

def _phase4a_resume(self,campaign_id,actor_id):
    if str(actor_id).upper()!='CEO': raise ValueError('CAMPAIGN_CONTROL_CEO_REQUIRED')
    op=self.ops_store.get_campaign_operation(campaign_id)
    if op is None or op.get('status')!='PAUSED': raise ValueError('CAMPAIGN_RESUME_INVALID_STATE')
    with self.ops_store._connect() as conn:
        conn.execute("UPDATE marketing_campaign_operations SET status='RUNNING',paused_at=NULL,updated_at=? WHERE campaign_id=?",(self.ops_store._now(),campaign_id)); conn.commit()
    self.store.update_campaign_status(campaign_id,'ACTIVE')
    self.ops_store.append_audit_event(campaign_id,'CAMPAIGN_RESUMED','CEO',actor_id,{})
    return self.ops_store.get_campaign_operation(campaign_id)

def _phase4a_cancel(self,campaign_id,actor_id):
    if str(actor_id).upper()!='CEO': raise ValueError('CAMPAIGN_CONTROL_CEO_REQUIRED')
    self.ops_store.update_campaign_operation_status(campaign_id,'CANCELLED')
    self.store.update_campaign_status(campaign_id,'CANCELLED')
    for task in self.store.list_campaign_tasks(campaign_id):
        if task.get('status') not in {'DONE','CANCELLED'}:
            self.store.update_campaign_task_status(task['task_id'],'CANCELLED')
            top=self.ops_store.get_task_operation(task['task_id'])
            if top: self.ops_store.update_task_operation(task['task_id'],status='CANCELLED')
    self.ops_store.append_audit_event(campaign_id,'CAMPAIGN_CANCELLED','CEO',actor_id,{})
    return self.ops_store.get_campaign_operation(campaign_id)

CampaignWorkflowOrchestrator.pause_phase4a=_phase4a_pause
CampaignWorkflowOrchestrator.resume_phase4a=_phase4a_resume
CampaignWorkflowOrchestrator.cancel_phase4a=_phase4a_cancel

# Phase 4-B deterministic automated campaign extensions ----------------------
def _phase4b_plan_content_tasks(self,campaign_id,brief):
    if getattr(self,'ops_store',None) is None: raise ValueError('PHASE4B_OPS_STORE_REQUIRED')
    op=self.ops_store.get_campaign_operation(campaign_id)
    if not op or op.get('status') not in {'APPROVED','PLANNED','RUNNING'}: raise ValueError('PHASE4B_BRIEF_APPROVAL_REQUIRED')
    plans=[p for p in self.ops_store.list_channel_plans(campaign_id) if p.get('approved_snapshot')]
    if not plans: raise ValueError('PHASE4B_APPROVED_CHANNEL_PLAN_REQUIRED')
    priority=self._campaign_or_raise(campaign_id).get('priority','NORMAL')
    created=[]
    def ensure(tid,title,aid,deps,input_data):
        if self.store.get_campaign_task(tid) is None:
            self.store.create_campaign_task({'task_id':tid,'campaign_id':campaign_id,'title':title,'description':'Phase 4-B automated campaign task','status':'TODO','priority':priority,'assigned_agent_id':aid,'depends_on':deps,'input':input_data,'output':{}})
        self.ops_store.initialize_task(tid); created.append(self.store.get_campaign_task(tid)); return tid
    master_id=ensure(f'{campaign_id}-MASTER','Phase4B Master Content','05',[],{'phase':'4-B','phase4b_type':'MASTER_CONTENT','brief_id':brief.get('brief_id')})
    master_qa_id=ensure(f'{campaign_id}-MASTER-QA','Phase4B Master QA','09',[master_id],{'phase':'4-B','phase4b_type':'MASTER_QA','qa_scope':'MASTER','source_task_id':master_id})
    for p in plans:
        ch=p['channel']
        adapt_id=ensure(f'{campaign_id}-ADAPT-{ch}',f'{ch} Adaptation','06',[master_qa_id],{'phase':'4-B','phase4b_type':f'CHANNEL_ADAPTATION:{ch}','channel':ch,'brief_id':brief.get('brief_id'),'master_task_id':master_id})
        ensure(f'{campaign_id}-QA-{ch}',f'{ch} QA','09',[adapt_id],{'phase':'4-B','phase4b_type':f'CHANNEL_QA:{ch}','qa_scope':'CHANNEL','channel':ch,'source_task_id':adapt_id})
    self.ops_store.update_campaign_operation_status(campaign_id,'PLANNED')
    self.ops_store.append_audit_event(campaign_id,'PHASE4B_CONTENT_DAG_PLANNED','SYSTEM','ORCHESTRATOR',{'channels':[p['channel'] for p in plans],'master_qa_task_id':master_qa_id})
    return created

def _phase4b_pause(self,campaign_id,actor_id,now=None):
    if str(actor_id).upper()!='CEO': raise ValueError('CAMPAIGN_CONTROL_CEO_REQUIRED')
    now=now or datetime.now(timezone.utc)
    op=self.ops_store.get_campaign_operation(campaign_id)
    if not op or op.get('status') not in {'RUNNING','PLANNED'}: raise ValueError('CAMPAIGN_PAUSE_INVALID_STATE')
    stamp=now.isoformat()
    with self.ops_store._connect() as conn:
        conn.execute("UPDATE marketing_campaign_operations SET status='PAUSED',paused_at=?,updated_at=? WHERE campaign_id=?",(stamp,stamp,campaign_id)); conn.commit()
    try:self.store.update_campaign_status(campaign_id,'PAUSED')
    except ValueError: pass
    self.ops_store.append_audit_event(campaign_id,'CAMPAIGN_PAUSED','CEO',actor_id,{'paused_at':stamp})
    return self.ops_store.get_campaign_operation(campaign_id)

def _phase4b_resume(self,campaign_id,actor_id,now=None):
    if str(actor_id).upper()!='CEO': raise ValueError('CAMPAIGN_CONTROL_CEO_REQUIRED')
    now=now or datetime.now(timezone.utc); op=self.ops_store.get_campaign_operation(campaign_id)
    if not op or op.get('status')!='PAUSED' or not op.get('paused_at'): raise ValueError('CAMPAIGN_RESUME_INVALID_STATE')
    paused=datetime.fromisoformat(op['paused_at']); seconds=max(0,int((now-paused).total_seconds()))
    campaign=self.store.get_campaign(campaign_id)
    if campaign and campaign.get('due_at'):
        due=datetime.fromisoformat(campaign['due_at']); new_due=due+timedelta(seconds=seconds)
        with self.store._connect() as conn:
            conn.execute('UPDATE marketing_campaigns SET due_at=?,updated_at=? WHERE campaign_id=?',(new_due.isoformat(),self.store._now(),campaign_id)); conn.commit()
        from campaign_schedule_service import CampaignScheduleService
        schedule_service=CampaignScheduleService()
        plan_map={p['channel']:p for p in self.ops_store.list_channel_plans(campaign_id)}
        for sch in self.ops_store.list_schedules(campaign_id):
            if sch.get('status')!='SCHEDULED':
                continue
            plan=plan_map.get(sch['channel']) or {'windows':[sch.get('window') or ['09:00','18:00']]}
            shifted=schedule_service.shift_to_approved_window(
                scheduled_at=sch['scheduled_at'],shift_seconds=seconds,
                windows=plan.get('windows'),due_at=new_due.isoformat()
            )
            self.ops_store.update_schedule(sch['schedule_id'],shifted,'PAUSE_RESUME_SHIFT')
    with self.ops_store._connect() as conn:
        conn.execute("UPDATE marketing_campaign_operations SET status='RUNNING',paused_at=NULL,updated_at=? WHERE campaign_id=?",(now.isoformat(),campaign_id)); conn.commit()
    try:self.store.update_campaign_status(campaign_id,'ACTIVE')
    except ValueError: pass
    self.ops_store.append_audit_event(campaign_id,'CAMPAIGN_RESUMED','CEO',actor_id,{'pause_seconds':seconds})
    return {'operation':self.ops_store.get_campaign_operation(campaign_id),'pause_seconds':seconds}

CampaignWorkflowOrchestrator.plan_phase4b_content_tasks=_phase4b_plan_content_tasks
CampaignWorkflowOrchestrator.pause_phase4b=_phase4b_pause
CampaignWorkflowOrchestrator.resume_phase4b=_phase4b_resume
