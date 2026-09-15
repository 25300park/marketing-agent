import hashlib, json, uuid
from datetime import datetime
from src.foundations.attribution_contracts import ATTRIBUTION_WINDOWS_DAYS, STRONG_TOUCHPOINTS, WEAK_TOUCHPOINTS, SECRET_FIELDS, PII_FIELDS, CONVERSION_HIERARCHY, REVIEW_ACTIONS

class AttributionService:
    def __init__(self,store): self.store=store
    def secret_safe(self,value):
        text=json.dumps(value,sort_keys=True).lower()
        return not any(k in text for k in SECRET_FIELDS)
    def pii_safe(self,value):
        text=json.dumps(value,sort_keys=True).lower()
        return not any(k in text for k in PII_FIELDS)
    def _dt(self,v): return datetime.fromisoformat(v.replace('Z','+00:00'))
    def _fingerprint(self,conversion,touchpoints,model_hint='RULE_V1'):
        ev={k:conversion.get(k) for k in ('conversion_event_id','lead_id','event_type','occurred_at','value','currency','historical','evidence_freshness')}
        t=[{k:x.get(k) for k in ('touchpoint_id','lead_id','provider','campaign_id','content_id','touchpoint_type','occurred_at','source_reference','confidence','evidence_quality')} for x in touchpoints]
        s=json.dumps({'conversion':ev,'touchpoints':t,'policy':model_hint},sort_keys=True,separators=(',',':'))
        return hashlib.sha256(s.encode()).hexdigest()
    def _eligible(self,conversion,touchpoints):
        conv_at=self._dt(conversion['occurred_at'])
        eligible=[]; invalid_sequence=[]
        for t in touchpoints:
            at=self._dt(t['occurred_at'])
            if at>conv_at:
                invalid_sequence.append(t); continue
            days=ATTRIBUTION_WINDOWS_DAYS.get(t.get('touchpoint_type'),0)
            if days and (conv_at-at).total_seconds() <= days*86400:
                eligible.append(t)
        return eligible, invalid_sequence
    def preview(self,conversion,touchpoints,direct_reference=None,source_claims=None):
        if not conversion.get('conversion_event_id') or not conversion.get('lead_id'):
            return {'result':'BLOCKED','reason':'MISSING_CONVERSION_IDENTITY'}
        if conversion.get('value') is not None and not conversion.get('currency'):
            return {'result':'BLOCKED','reason':'INVALID_CURRENCY'}
        if conversion.get('evidence_freshness')=='STALE':
            return {'result':'BLOCKED','reason':'ATTRIBUTION_REVALIDATION_REQUIRED'}
        if not self.secret_safe({'conversion':conversion,'touchpoints':touchpoints}):
            return {'result':'BLOCKED','reason':'SECRET_UNSAFE'}
        if not self.pii_safe({'conversion':conversion,'touchpoints':touchpoints}):
            return {'result':'BLOCKED','reason':'PII_UNSAFE'}
        eligible, invalid_sequence=self._eligible(conversion,touchpoints)
        if invalid_sequence:
            return {'result':'BLOCKED','reason':'INVALID_ATTRIBUTION_SEQUENCE'}
        fp=self._fingerprint(conversion,touchpoints)
        historical=bool(conversion.get('historical'))
        conflicted=False
        if source_claims:
            claims={v for v in source_claims.values() if v}
            conflicted=len(claims)>1
        if historical:
            model='UNKNOWN'; primary_tp=None; review=False; quality='INSUFFICIENT'; confidence='UNKNOWN'
        elif conflicted:
            model='UNKNOWN'; primary_tp=None; review=True; quality='CONFLICTED'; confidence='UNKNOWN'
        else:
            primary_tp=None; model='UNKNOWN'; review=False; quality='INSUFFICIENT'; confidence='UNKNOWN'
            if direct_reference and direct_reference.get('touchpoint_id'):
                primary_tp=next((t for t in eligible if t.get('touchpoint_id')==direct_reference['touchpoint_id']),None)
                if primary_tp:
                    model='DIRECT'; quality=primary_tp.get('evidence_quality','VERIFIED'); confidence='HIGH'
            if model=='UNKNOWN' and eligible:
                strong=[t for t in eligible if t.get('touchpoint_type') in STRONG_TOUCHPOINTS]
                pool=strong or [t for t in eligible if t.get('touchpoint_type') in WEAK_TOUCHPOINTS]
                if pool:
                    primary_tp=max(pool,key=lambda t:self._dt(t['occurred_at']))
                    model='LAST_TOUCH'; quality=primary_tp.get('evidence_quality') or ('STRONG' if primary_tp.get('touchpoint_type') in STRONG_TOUCHPOINTS else 'WEAK')
                    confidence=primary_tp.get('confidence') or ('MEDIUM' if primary_tp.get('touchpoint_type') in STRONG_TOUCHPOINTS else 'LOW')
        primary=self._record(conversion,primary_tp,model,'PRIMARY' if model!='UNKNOWN' else 'UNKNOWN',fp,quality,confidence,historical)
        assisted=[]
        if model in ('DIRECT','LAST_TOUCH'):
            for t in eligible:
                if primary_tp and t.get('touchpoint_id')==primary_tp.get('touchpoint_id'): continue
                assisted.append(self._record(conversion,t,'ASSISTED','ASSISTED',fp,t.get('evidence_quality','MODERATE'),t.get('confidence','LOW'),historical))
        return {'result':'PASS','fingerprint':fp,'primary':primary,'assisted':assisted,'review_required':review}
    def _record(self,conversion,touchpoint,model,role,fp,quality,confidence,historical):
        t=touchpoint or {}
        return {
            'attribution_id':str(uuid.uuid5(uuid.NAMESPACE_URL, f"{fp}|{role}|{t.get('touchpoint_id') or 'none'}|{model}")),'version':'ATTRIBUTION_CONVERSION_MEASUREMENT/v1',
            'fingerprint':fp,'conversion_event_id':conversion.get('conversion_event_id'),'lead_id':conversion.get('lead_id'),
            'conversion_event_type':conversion.get('event_type'),'model':model,'role':role,
            'provider':t.get('provider'),'campaign_id':t.get('campaign_id'),'content_id':t.get('content_id'),
            'execution_id':t.get('execution_id'),'provider_object_id':t.get('provider_object_id'),'touchpoint_id':t.get('touchpoint_id'),
            'weight':1.0 if role=='PRIMARY' and model in ('DIRECT','LAST_TOUCH') else None,
            'confidence':confidence,'evidence_quality':quality,'historical':historical,
            'attributed_revenue':conversion.get('value') if role=='PRIMARY' and model in ('DIRECT','LAST_TOUCH') else None,
            'currency':conversion.get('currency'),'accounting_revenue_authority':False,'cost_mutation_authority':False,
            'lead_merge_performed':False,'upstream_outcome_mutated':False,'upstream_conversion_mutated':False,
            'optimization_authority':False,'publishing_authority':False,'budget_mutation_authority':False,
            'evidence_refs':list(t.get('evidence_refs') or []) + ([conversion.get('evidence_ref')] if conversion.get('evidence_ref') else [])
        }
    def evaluate(self,conversion,touchpoints,direct_reference=None,source_claims=None):
        self.store.append_event('ATTRIBUTION_EVALUATION_STARTED',{'conversion_event_id':conversion.get('conversion_event_id')})
        result=self.preview(conversion,touchpoints,direct_reference,source_claims)
        if result.get('result')!='PASS':
            if result.get('reason')=='ATTRIBUTION_REVALIDATION_REQUIRED': self.store.append_event('ATTRIBUTION_INPUT_STALE',result)
            return result
        if self.store.append_attribution(result['primary']) is False:
            return {'result':'DUPLICATE','fingerprint':result['fingerprint'],'primary':self.store.attributions()[-1] if self.store.attributions() else result['primary']}
        for a in result['assisted']:
            self.store.append_attribution(a)
            self.store.append_event('ASSISTED_ATTRIBUTION_CREATED',{'attribution_id':a['attribution_id']})
        event={'DIRECT':'DIRECT_ATTRIBUTION_CREATED','LAST_TOUCH':'LAST_TOUCH_ATTRIBUTION_CREATED','UNKNOWN':'UNKNOWN_ATTRIBUTION_CREATED'}[result['primary']['model']]
        self.store.append_event(event,{'attribution_id':result['primary']['attribution_id']})
        if result['review_required']:
            self.store.append_event('ATTRIBUTION_CONFLICT_DETECTED',{'attribution_id':result['primary']['attribution_id']})
            self.store.append_event('ATTRIBUTION_REVIEW_REQUIRED',{'attribution_id':result['primary']['attribution_id']})
        self.store.append_event('ATTRIBUTION_EVALUATION_COMPLETED',{'conversion_event_id':conversion.get('conversion_event_id')})
        return result
    def review(self,attribution_id,action,reviewer,replacement=None):
        if action not in REVIEW_ACTIONS or not reviewer: return {'result':'BLOCKED','reason':'INVALID_REVIEW'}
        old=self.store.get(attribution_id)
        if not old: return {'result':'BLOCKED','reason':'ATTRIBUTION_NOT_FOUND'}
        new=dict(old)
        new.update(replacement or {})
        new['attribution_id']=str(uuid.uuid4()); new['reviewed_by']=reviewer; new['review_action']=action
        new['supersedes_attribution_id']=attribution_id; new['fingerprint']=hashlib.sha256((old.get('fingerprint','')+'|review|'+new['attribution_id']).encode()).hexdigest()
        if action=='MARK_UNKNOWN' or action=='REJECT':
            new.update(model='UNKNOWN',role='UNKNOWN',provider=None,campaign_id=None,content_id=None,touchpoint_id=None,weight=None,attributed_revenue=None,confidence='UNKNOWN',evidence_quality='INSUFFICIENT')
        elif action=='CONFIRM':
            new['role']='PRIMARY'; new['weight']=1.0 if new.get('model') in ('DIRECT','LAST_TOUCH') else None
        self.store.append_attribution(new); self.store.append_review(attribution_id,action,reviewer,new)
        self.store.append_event('ATTRIBUTION_REVIEWED',{'old':attribution_id,'new':new['attribution_id']})
        self.store.append_event('ATTRIBUTION_SUPERSEDED',{'old':attribution_id,'new':new['attribution_id']})
        return {'result':'PASS','record':new}
    def safe_rates(self,c):
        def rate(n,d): return None if not d else n/d
        return {
          'click_to_lead_rate':rate(c.get('leads',0),c.get('clicks',0)),
          'lead_to_qualified_rate':rate(c.get('qualified_leads',0),c.get('leads',0)),
          'qualified_to_viewing_rate':rate(c.get('viewings',0),c.get('qualified_leads',0)),
          'viewing_to_contract_rate':rate(c.get('contracts',0),c.get('viewings',0)),
          'contract_to_transaction_rate':rate(c.get('transactions',0),c.get('contracts',0))}
    def read_model(self):
        rows=self.store.attributions()
        providers={}; campaigns={}; content={}; funnel={k:0 for k in CONVERSION_HIERARCHY}
        primary=[r for r in rows if r.get('role') in ('PRIMARY','UNKNOWN')]
        for r in primary:
            p=r.get('provider') or 'UNKNOWN'; providers[p]=providers.get(p,0)+1
            if r.get('campaign_id'): campaigns[r['campaign_id']]=campaigns.get(r['campaign_id'],0)+1
            if r.get('content_id'): content[r['content_id']]=content.get(r['content_id'],0)+1
            if r.get('conversion_event_type') in funnel: funnel[r['conversion_event_type']]+=1
        total=len(primary); unknown=sum(1 for r in primary if r.get('model')=='UNKNOWN'); direct=sum(1 for r in primary if r.get('model')=='DIRECT'); last=sum(1 for r in primary if r.get('model')=='LAST_TOUCH'); assisted=sum(1 for r in rows if r.get('role')=='ASSISTED')
        q={'attributed_rate':None if total==0 else (total-unknown)/total,'unknown_rate':None if total==0 else unknown/total,'direct_rate':None if total==0 else direct/total,'last_touch_rate':None if total==0 else last/total,'assisted_count':assisted}
        return {'providers':providers,'campaigns':campaigns,'content':content,'funnel':funnel,'quality_metrics':q,'attributions':rows}
