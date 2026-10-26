# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib
import json

# MVP-2: QA criteria sent to Agent 09 for every campaign QA task.
QA_CRITERIA = (
    "1. factual accuracy",
    "2. unverified claims (prices, yields, statistics, laws that are not provided/verified)",
    "3. Philippine lease/legal wording (no legal advice; no wrong legal claims)",
    "4. misleading generalization",
    "5. MRHOMES service claim accuracy (do not promise services/results that are not confirmed)",
    "6. audience fit (Philippine locals, foreign residents, expats, investors)",
    "7. SEO/content quality (title, meta description, structure, completeness, language)",
    "8. publish safety (nothing should be published externally by this review)",
)


PROVIDER_FAILURE_PREFIXES = ("[PROVIDER_FAILURE]", "[STRUCTURED_OUTPUT_ERROR]")
GENERATION_FAILURE_PREFIXES = ("[LONG_FORM_GENERATION_FAILED]",)


def _extract_json_object(text):
    """Parse a JSON object from plain text, ```json fences or text with a JSON object inside."""
    value = str(text or "").strip()
    if value.startswith("```"):
        value = value.strip("`")
        if value.lower().startswith("json"):
            value = value[4:].strip()
    try:
        parsed = json.loads(value)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass
    start, end = value.find("{"), value.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(value[start:end + 1])
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            return None
    return None


class CampaignAgentExecutionService:
    def __init__(self, base_store, ops_store, agent_executor):
        self.base_store=base_store; self.ops_store=ops_store; self.agent_executor=agent_executor

    def _brief_context(self, campaign_id):
        try:
            brief = self.base_store.get_latest_campaign_brief(campaign_id, status='READY')
        except Exception:
            brief = None
        if not brief:
            return None
        return {
            'title': brief.get('title'),
            'objective': brief.get('objective'),
            'target_audience': brief.get('target_audience'),
            'key_message': brief.get('key_message'),
            'channels': brief.get('channels'),
        }

    def _ceo_instruction(self, campaign_id):
        try:
            op = self.ops_store.get_campaign_operation(campaign_id) if self.ops_store else None
        except Exception:
            op = None
        return str((op or {}).get('instruction') or '')

    def _consume_provenance(self):
        """Provider/model identity of the generation just performed (bridge executors only)."""
        owner=getattr(self.agent_executor,'__self__',None)
        consume=getattr(owner,'consume_last_provenance',None)
        if not callable(consume):
            return None
        try:
            return consume()
        except Exception:
            return None

    @staticmethod
    def _dep_text(dep_output):
        out = dep_output or {}
        structured = out.get('structured_result') if isinstance(out, dict) else None
        if isinstance(structured, dict) and structured.get('response'):
            return str(structured['response'])
        return json.dumps(out, ensure_ascii=False, sort_keys=True)

    def execute(self, campaign_id, task):
        deps=[]
        dep_agents=[]
        for dep_id in task.get('depends_on',[]):
            dep=self.base_store.get_campaign_task(dep_id)
            if dep:
                deps.append({'task_id':dep_id,'output':dep.get('output',{})})
                if dep.get('assigned_agent_id'):
                    dep_agents.append(str(dep['assigned_agent_id']).zfill(2))
        input_data=task.get('input') or {}
        agent_id=str(task.get('assigned_agent_id','')).zfill(2)
        is_scoped_qa=bool(input_data.get('qa_scope'))
        is_qa=is_scoped_qa or agent_id=='09'
        qa_instruction=''
        if is_qa:
            qa_instruction=(
                '\nFor this QA task, return JSON only with keys decision, reason and '
                'responsible_task_keys. decision must be PASS, REVISE, or BLOCK. '
                'responsible_task_keys lists the agent ids that must revise their work '
                '(empty list for PASS).'
            )
        prompt=(
            '=== [MRHOMES Campaign Task] ===\n'
            f"Campaign ID: {campaign_id}\nTask ID: {task['task_id']}\nAgent ID: {task.get('assigned_agent_id')}\n"
            f"Task: {task.get('title')}\nInput: {input_data}\nDependencies: {deps}\n"
            'Perform only this assigned task. Do not mutate campaign state, approvals, retry counters, or publisher gates.'
        )
        brief=self._brief_context(campaign_id)
        ceo_instruction=self._ceo_instruction(campaign_id)
        if brief or ceo_instruction:
            prompt+=(
                f"\n\nCEO instruction: {ceo_instruction}\n"
                f"Campaign brief: {json.dumps(brief, ensure_ascii=False)}\n"
                'Content language: English unless the CEO instruction explicitly requests another language. '
                'Audience: Philippine locals, foreign residents, expats and investors. '
                'External publishing is OFF; produce a draft only. Do not invent unverified facts, prices or statistics.'
            )
        if is_qa:
            reviewed='\n\n---\n'.join(self._dep_text(d.get('output')) for d in deps) or '(no content provided)'
            prompt+=(
                '\n\nReview the content below against these criteria:\n'
                + '\n'.join(QA_CRITERIA)
                + '\n\n=== CONTENT UNDER REVIEW ===\n' + reviewed + '\n=== END CONTENT ==='
            )
        prompt+=qa_instruction
        result=self.agent_executor(agent_id,prompt)
        provenance=self._consume_provenance()
        if result is None:
            raise RuntimeError('AGENT_EXECUTION_EMPTY_RESPONSE')
        # A provider/generation failure is text from the bridge, not agent work: never store it as DONE output.
        if isinstance(result,str) and result.lstrip().startswith(PROVIDER_FAILURE_PREFIXES):
            raise RuntimeError('AGENT_PROVIDER_UNAVAILABLE')
        if isinstance(result,str) and result.lstrip().startswith(GENERATION_FAILURE_PREFIXES):
            raise RuntimeError('AGENT_GENERATION_FAILED')
        if isinstance(result,dict):
            safe=result
        else:
            text=str(result).strip()
            if is_qa:
                parsed=_extract_json_object(text)
                if parsed is None:
                    if is_scoped_qa:
                        raise RuntimeError('PHASE4B_QA_JSON_REQUIRED')
                    # Campaign (4-A) QA without a JSON decision: keep the raw text;
                    # CampaignQaService will reject it as QA_DECISION_INVALID.
                    safe={'response':text}
                else:
                    safe=parsed
            else:
                safe={'response':str(result)}
        if is_qa and isinstance(safe,dict) and 'decision' in safe:
            safe=dict(safe)
            safe['decision']=str(safe.get('decision','')).strip().upper()
            keys=safe.get('responsible_task_keys')
            if not isinstance(keys,list):
                keys=[]
            if safe['decision']=='REVISE' and not keys:
                keys=sorted(set(dep_agents))
            safe['responsible_task_keys']=[str(k).zfill(2) if str(k).isdigit() else str(k) for k in keys]
        if provenance and isinstance(safe,dict):
            safe=dict(safe)
            safe['provenance']=provenance   # non-secret: provider, model, fallback_used, attempts
        encoded=json.dumps(safe,sort_keys=True,ensure_ascii=False)
        ref='TASKRESULT-'+hashlib.sha256(encoded.encode('utf-8')).hexdigest()[:24]
        return {'result':safe,'result_ref':ref}
