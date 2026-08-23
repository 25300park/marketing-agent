# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib
import json

class CampaignAgentExecutionService:
    def __init__(self, base_store, ops_store, agent_executor):
        self.base_store=base_store; self.ops_store=ops_store; self.agent_executor=agent_executor

    def execute(self, campaign_id, task):
        deps=[]
        for dep_id in task.get('depends_on',[]):
            dep=self.base_store.get_campaign_task(dep_id)
            if dep:
                deps.append({'task_id':dep_id,'output':dep.get('output',{})})
        input_data=task.get('input') or {}
        qa_instruction=''
        if input_data.get('qa_scope'):
            qa_instruction=(
                '\nFor this QA task, return JSON only with keys decision and reason. '
                'decision must be PASS, REVISE, or BLOCK.'
            )
        prompt=(
            '=== [MRHOMES Campaign Task] ===\n'
            f"Campaign ID: {campaign_id}\nTask ID: {task['task_id']}\nAgent ID: {task.get('assigned_agent_id')}\n"
            f"Task: {task.get('title')}\nInput: {input_data}\nDependencies: {deps}\n"
            'Perform only this assigned task. Do not mutate campaign state, approvals, retry counters, or publisher gates.'
            + qa_instruction
        )
        result=self.agent_executor(str(task.get('assigned_agent_id','')).zfill(2),prompt)
        if result is None:
            raise RuntimeError('AGENT_EXECUTION_EMPTY_RESPONSE')
        if isinstance(result,dict):
            safe=result
        else:
            text=str(result).strip()
            if input_data.get('qa_scope'):
                if text.startswith('```'):
                    text=text.strip('`')
                    if text.lower().startswith('json'):
                        text=text[4:].strip()
                try:
                    parsed=json.loads(text)
                except Exception as exc:
                    raise RuntimeError('PHASE4B_QA_JSON_REQUIRED') from exc
                if not isinstance(parsed,dict):
                    raise RuntimeError('PHASE4B_QA_JSON_REQUIRED')
                safe=parsed
            else:
                safe={'response':str(result)}
        encoded=json.dumps(safe,sort_keys=True,ensure_ascii=False)
        ref='TASKRESULT-'+hashlib.sha256(encoded.encode('utf-8')).hexdigest()[:24]
        return {'result':safe,'result_ref':ref}
