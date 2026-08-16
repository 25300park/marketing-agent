# -*- coding: utf-8 -*-
"""
Phase 2-B
Campaign Agent Workflow Orchestrator

This module coordinates campaign tasks without weakening any Phase 1
approval/publisher controls. Agent execution is injected so tests can use
deterministic fake executors and production can use GeminiAgentBridge.
"""

from __future__ import annotations

from datetime import datetime, timezone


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
        self.ops_store.append_audit_event(campaign_id,'TASK_COMPLETED','AGENT',task.get('assigned_agent_id',''),{'result_ref':outcome['result_ref']},task_id=task['task_id'])
        results.append({'task_id':task['task_id'],'ok':True,'result':outcome['result']})
        executed += 1
        self.refresh_campaign(campaign_id)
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
