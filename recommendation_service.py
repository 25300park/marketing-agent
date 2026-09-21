# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib,json,math
from statistics import mean
from src.foundations.recommendation_contracts import *
from recommendation_rules import evaluate_recommendation_rules
from recommendation_comparator import evaluate_cross_phase_agreement

DISCLAIMER='SIMULATED MARKETING RECOMMENDATIONS'
ADVISORY='ADVISORY ONLY'
NO_OPTIMIZATION='NO AUTOMATIC OPTIMIZATION'


def normalize_recommendation_evidence(item):
    d=dict(item or {})
    forbidden={'customer_name','phone_number','email_address','person_id','crm_notes','message_content','payment_information','individual_revenue'}
    if any(k in d for k in forbidden):raise ValueError('PII_EVIDENCE_FORBIDDEN')
    return {k:d.get(k) for k in ('source_phase','snapshot_id','evidence_ref','metric','value','classification','relative_position','trend','state','source_type','data_quality') if d.get(k) is not None}

def has_minimum_recommendation_evidence(candidate):
    if candidate.get('recommendation_type')=='DATA_QUALITY_REVIEW':return bool(candidate.get('primary_evidence'))
    return bool(candidate.get('primary_evidence')) and bool(candidate.get('supporting_evidence'))

def _weighted(parts,weights):
    vals={k:float(v) for k,v in parts.items() if v is not None and math.isfinite(float(v))};total=sum(weights[k] for k in vals)
    if not vals or total<=0:return {'score':None,'breakdown':{},'normalized_weights':{}}
    nw={k:weights[k]/total for k in vals};score=sum(max(0,min(100,vals[k]))*nw[k] for k in vals)
    return {'score':round(score,4),'breakdown':{k:round(max(0,min(100,vals[k]))*nw[k],4) for k in vals},'normalized_weights':nw}

def calculate_recommendation_priority(*,impact_potential,evidence_strength,goal_relevance,urgency,data_quality):
    r=_weighted({'impact_potential':impact_potential,'evidence_strength':evidence_strength,'goal_relevance':goal_relevance,'urgency':urgency,'data_quality':data_quality},{'impact_potential':.30,'evidence_strength':.25,'goal_relevance':.20,'urgency':.15,'data_quality':.10});s=r['score']
    r['classification']='INSUFFICIENT_DATA' if s is None else ('CRITICAL_REVIEW' if s>=85 else 'HIGH' if s>=70 else 'MEDIUM' if s>=50 else 'LOW');return r

def calculate_recommendation_confidence(*,data_completeness,cross_phase_agreement,historical_support,evidence_recency,source_quality):
    agreement={'STRONG':100,'MODERATE':75,'WEAK':40,'INSUFFICIENT_DATA':None}.get(str(cross_phase_agreement).upper(),cross_phase_agreement)
    r=_weighted({'data_completeness':data_completeness,'cross_phase_agreement':agreement,'historical_support':historical_support,'evidence_recency':evidence_recency,'source_quality':source_quality},{'data_completeness':.30,'cross_phase_agreement':.30,'historical_support':.20,'evidence_recency':.10,'source_quality':.10});s=r['score']
    r['classification']='INSUFFICIENT_EVIDENCE' if s is None else ('HIGH_CONFIDENCE' if s>=80 else 'MEDIUM_CONFIDENCE' if s>=55 else 'LOW_CONFIDENCE');return r

def classify_recommendation_risk(kind):
    k=validate_recommendation_type(kind)
    if k in {'CHANNEL_REDUCTION_REVIEW','CHANNEL_FOCUS_REVIEW','COST_EFFICIENCY_REVIEW','ROI_IMPROVEMENT_REVIEW'}:return 'HIGH'
    if k in {'FUNNEL_BOTTLENECK_REVIEW','LEAD_QUALITY_REVIEW','CAMPAIGN_GOAL_ALIGNMENT_REVIEW'}:return 'MEDIUM'
    return 'LOW'

def resolve_authority_requirement(kind):
    return 'CEO' if classify_recommendation_risk(kind)=='HIGH' else ('MARKETING_MANAGER' if classify_recommendation_risk(kind)=='MEDIUM' else 'NONE')

def validate_advisory_recommendation_text(text):
    s=str(text or '').lower();forbidden=('do this now','automatically increase','guaranteed','will improve','will increase sales','optimize now','increase budget','pause channel','republish now')
    return not any(x in s for x in forbidden)

def build_recommendation_fingerprint(candidate):
    payload={k:candidate.get(k) for k in ('campaign_id','recommendation_type','scope_type','scope_ref','analysis_version')};payload['evidence']=candidate.get('evidence_refs') or candidate.get('evidence_snapshot_ids') or []
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def apply_recommendation_limits(candidates):
    rows=sorted(candidates,key=lambda x:(-(x.get('priority_score') or -1),-(x.get('confidence_score') or -1),str(x.get('recommendation_fingerprint') or '')));out=[];counts={}
    for x in rows:
        t=x['recommendation_type']
        if len(out)>=10:break
        if counts.get(t,0)>=3:continue
        out.append(x);counts[t]=counts.get(t,0)+1
    return out

def derive_recommendation_analysis_state(*,phase5_2_available,available_optional,failed_optional=0):
    if not phase5_2_available:return 'NOT_READY'
    if available_optional<=0 and failed_optional>0:return 'FAILED'
    if available_optional<=0:return 'READY'
    return 'PARTIAL' if failed_optional>0 else 'AVAILABLE'

class RecommendationService:
    def __init__(self,base_store,recommendation_store,performance_store=None,channel_store=None,content_store=None,funnel_store=None,cost_store=None):
        self.base_store=base_store;self.store=recommendation_store;self.performance_store=performance_store;self.channel_store=channel_store;self.content_store=content_store;self.funnel_store=funnel_store;self.cost_store=cost_store

    @staticmethod
    def _source_mode(source_type):
        value=str(source_type or 'SIMULATED').upper()
        return value if value in {'REAL','IMPORTED','SIMULATED','DERIVED'} else 'UNKNOWN'

    @classmethod
    def _mode_disclaimer(cls,mode):
        return (
            DISCLAIMER
            if cls._source_mode(mode)=='SIMULATED'
            else 'SOURCE-BOUND MARKETING RECOMMENDATIONS'
        )

    def _performance_mode(self,cid=None):
        if not self.performance_store:
            return 'SIMULATED'

        if cid is not None and hasattr(
            self.performance_store,
            'latest_snapshot',
        ):
            snap=self.performance_store.latest_snapshot(cid)
            return self._source_mode(
                (snap or {}).get('source_type')
            )

        rows=(
            self.performance_store.list_snapshots()
            if hasattr(
                self.performance_store,
                'list_snapshots',
            )
            else []
        )

        latest={}
        for row in rows:
            latest[str(row.get('campaign_id'))]=row

        source_types=sorted({
            self._source_mode(row.get('source_type'))
            for row in latest.values()
        })

        if not source_types:
            return 'SIMULATED'
        if len(source_types)==1:
            return source_types[0]
        if 'REAL' in source_types:
            return 'REAL'
        if 'IMPORTED' in source_types:
            return 'IMPORTED'
        if 'DERIVED' in source_types:
            return 'DERIVED'
        return 'SIMULATED'

    def _campaign(self,cid):
        c=self.base_store.get_campaign(cid) if hasattr(self.base_store,'get_campaign') else None
        if c is None:raise ValueError('CAMPAIGN_NOT_FOUND')
        return c
    def collect_campaign_recommendation_evidence(self,cid):
        self._campaign(cid);ctx={'campaign_id':str(cid),'channels':[],'contents':[],'data_quality_gaps':[]}
        if self.performance_store:
            p=self.performance_store.latest_snapshot(cid) if hasattr(self.performance_store,'latest_snapshot') else None
            ctx['performance']=p or {};ctx['phase5_2_available']=self.performance_store.get_state(cid).get('state')=='AVAILABLE'
        else:ctx['phase5_2_available']=True;ctx['performance']={}
        if self.channel_store:
            ch=self.channel_store.list_snapshots(cid) if hasattr(self.channel_store,'list_snapshots') else []
            for x in ch:
                ctx['channels'].append({'channel':x.get('channel'),'effectiveness':x.get('classification'),'classification':x.get('classification'),'contribution_classification':x.get('contribution_classification'),'trend':x.get('trend'),'effectiveness_evidence':{'source_phase':'5-3','snapshot_id':x.get('snapshot_id'),'classification':x.get('classification')},'trend_evidence':{'source_phase':'5-3','snapshot_id':x.get('snapshot_id'),'trend':x.get('trend')}})
        if self.content_store:
            co=self.content_store.list_snapshots(cid) if hasattr(self.content_store,'list_snapshots') else []
            for x in co:ctx['contents'].append({'content_ref':x.get('content_ref'),'classification':x.get('classification'),'longevity':x.get('longevity'),'attributes':x.get('content_attributes') or x.get('attributes') or {},'effectiveness_evidence':{'source_phase':'5-4','snapshot_id':x.get('snapshot_id'),'classification':x.get('classification')}})
        if self.funnel_store:
            f=self.funnel_store.latest_snapshot(cid,'CAMPAIGN','CAMPAIGN') if hasattr(self.funnel_store,'latest_snapshot') else None
            ctx['funnel']=f or {}
        if self.cost_store:
            c=self.cost_store.latest_snapshot(cid,'CAMPAIGN','CAMPAIGN') if hasattr(self.cost_store,'latest_snapshot') else None
            ctx['cost_roi']=c or {}
        for name in ('channels','contents','funnel','cost_roi'):
            if not ctx.get(name):ctx['data_quality_gaps'].append(name.upper()+'_EVIDENCE_MISSING')
        return ctx
    def _enrich_channel_context(self,ctx):
        if self.funnel_store:
            for ch in ctx['channels']:
                f=self.funnel_store.latest_snapshot(ctx['campaign_id'],'CHANNEL',str(ch['channel']).upper())
                if f:ch['funnel_health']=f.get('classification');ch['funnel_evidence']={'source_phase':'5-5','snapshot_id':f.get('snapshot_id'),'classification':f.get('classification')}
        if self.cost_store:
            for ch in ctx['channels']:
                c=self.cost_store.latest_snapshot(ctx['campaign_id'],'CHANNEL',str(ch['channel']).upper())
                if c:ch['cost_classification']=c.get('classification');ch['cost_evidence']={'source_phase':'5-6','snapshot_id':c.get('snapshot_id'),'classification':c.get('classification')}
        return ctx
    def _build_candidate(self,cid,cand):
        primary=[normalize_recommendation_evidence(x) for x in cand.get('primary_evidence') or []];support=[normalize_recommendation_evidence(x) for x in cand.get('supporting_evidence') or []]
        cand={**cand,'campaign_id':str(cid),'primary_evidence':primary,'supporting_evidence':support,'analysis_version':MARKETING_RECOMMENDATION_VERSION}
        if not has_minimum_recommendation_evidence(cand):return None
        agreement=evaluate_cross_phase_agreement(primary+support)
        evidence_refs=[x.get('evidence_ref') or x.get('snapshot_id') or x.get('source_phase') for x in primary+support if x]
        cand['evidence_refs']=[str(x) for x in evidence_refs if x];cand['evidence_snapshot_ids']=[str(x.get('snapshot_id')) for x in primary+support if x.get('snapshot_id')]
        impact=90 if cand['recommendation_type'] in {'FUNNEL_BOTTLENECK_REVIEW','COST_EFFICIENCY_REVIEW','ROI_IMPROVEMENT_REVIEW'} else 70
        priority=calculate_recommendation_priority(impact_potential=impact,evidence_strength=min(100,50+15*len(primary+support)),goal_relevance=85,urgency=80 if cand['recommendation_type'] in {'FUNNEL_BOTTLENECK_REVIEW','DATA_QUALITY_REVIEW'} else 60,data_quality=75)
        confidence=calculate_recommendation_confidence(data_completeness=min(100,50+15*len(primary+support)),cross_phase_agreement=agreement['agreement'],historical_support=70,evidence_recency=90,source_quality=90)
        cand.update({'priority_score':priority['score'],'priority_classification':priority['classification'],'priority_breakdown':priority['breakdown'],'confidence_score':confidence['score'],'confidence_classification':confidence['classification'],'confidence_breakdown':confidence['breakdown'],'cross_phase_agreement':agreement['agreement'],'conflict_state':agreement['conflict_state'],'conflicting_evidence':agreement['conflicting_refs'],'risk_level':classify_recommendation_risk(cand['recommendation_type']),'authority_requirement':resolve_authority_requirement(cand['recommendation_type']),'status':'READY_FOR_REVIEW'})
        if not validate_advisory_recommendation_text(cand.get('title','')+' '+cand.get('summary','')):raise ValueError('NON_ADVISORY_RECOMMENDATION_TEXT')
        cand['recommendation_fingerprint']=build_recommendation_fingerprint(cand);return cand
    def analyze_campaign_recommendations(self,cid,*,calculated_at=None):
        ctx=self._enrich_channel_context(self.collect_campaign_recommendation_evidence(cid))
        if not ctx.get('phase5_2_available'):self.store.set_analysis_state(cid,'NOT_READY');return {'campaign_id':str(cid),'state':'NOT_READY','items':[]}
        self.store.set_analysis_state(cid,'ANALYZING');self.store.append_audit(cid,'RECOMMENDATION_ANALYSIS_STARTED',{})
        try:
            raw=evaluate_recommendation_rules(ctx);cands=[]
            existing={x.get('recommendation_fingerprint') for x in self.store.list_current(cid) if x.get('status') in ACTIVE_STATUSES}
            for x in raw:
                y=self._build_candidate(cid,x)
                if y and y['recommendation_fingerprint'] not in existing:cands.append(y)
            cands=apply_recommendation_limits(cands);saved=[]
            for x in cands:saved.append(self.store.append_snapshot(x))
            optional=sum(bool(ctx.get(k)) for k in ('channels','contents','funnel','cost_roi'));missing=sum(not bool(ctx.get(k)) for k in ('channels','contents','funnel','cost_roi'))
            state='PARTIAL' if optional and missing else ('AVAILABLE' if optional else 'READY');self.store.set_analysis_state(cid,state);self.store.append_audit(cid,'RECOMMENDATION_ANALYSIS_COMPLETED',{'generated':len(saved),'state':state})
            mode=self._performance_mode(cid)
            return {'campaign_id':str(cid),'state':state,'items':saved,'performance_mode':mode,'disclaimer':self._mode_disclaimer(mode),'advisory':ADVISORY,'optimization':NO_OPTIMIZATION,'external_delivery':'NO_EXTERNAL_DELIVERY'}
        except Exception as exc:
            self.store.set_analysis_state(cid,'FAILED',last_error=type(exc).__name__);self.store.append_audit(cid,'RECOMMENDATION_ANALYSIS_FAILED',{'error_code':type(exc).__name__});raise
    def acknowledge_recommendation(self,recommendation_id,*,actor,note=''):
        cur=self.store.get_current(recommendation_id)
        if not cur:raise ValueError('RECOMMENDATION_NOT_FOUND')
        if cur['status']!='READY_FOR_REVIEW':raise ValueError('RECOMMENDATION_TRANSITION_INVALID')
        row=self.store.set_lifecycle_projection(recommendation_id,'ACKNOWLEDGED',actor=actor,note=note);self.store.append_audit(row['campaign_id'],'RECOMMENDATION_ACKNOWLEDGED',{'actor':str(actor)},recommendation_id);return row
    def dismiss_recommendation(self,recommendation_id,*,actor,note=''):
        cur=self.store.get_current(recommendation_id)
        if not cur:raise ValueError('RECOMMENDATION_NOT_FOUND')
        if cur['status']!='READY_FOR_REVIEW':raise ValueError('RECOMMENDATION_TRANSITION_INVALID')
        row=self.store.set_lifecycle_projection(recommendation_id,'DISMISSED',actor=actor,note=note);self.store.append_audit(row['campaign_id'],'RECOMMENDATION_DISMISSED',{'actor':str(actor)},recommendation_id);return row
    def supersede_changed_recommendations(self,cid,active_fingerprints):
        changed=[]
        for row in self.store.list_current(cid):
            if row['status'] in ACTIVE_STATUSES and row['recommendation_fingerprint'] not in set(active_fingerprints):changed.append(self.store.set_lifecycle_projection(row['recommendation_id'],'SUPERSEDED'));self.store.append_audit(cid,'RECOMMENDATION_SUPERSEDED',{},row['recommendation_id'])
        return changed
    def expire_stale_recommendations(self,cid,recommendation_ids):
        out=[]
        for rid in recommendation_ids:
            cur=self.store.get_current(rid)
            if cur and cur['campaign_id']==str(cid) and cur['status'] in ACTIVE_STATUSES:out.append(self.store.set_lifecycle_projection(rid,'EXPIRED'));self.store.append_audit(cid,'RECOMMENDATION_EXPIRED',{},rid)
        return out
    def get_campaign_recommendations(self,cid):
        self._campaign(cid);snaps=self.store.list_snapshots(cid);states={x['recommendation_id']:x for x in self.store.list_current(cid)}
        latest={}
        for x in snaps:latest[x['recommendation_id']]=x
        items=[]
        for rid,x in latest.items():y=dict(x);y['status']=states.get(rid,{}).get('status',y['status']);items.append(y)
        mode=self._performance_mode(cid)
        return {'campaign_id':str(cid),'state':self.store.get_analysis_state(cid),'items':items,'performance_mode':mode,'disclaimer':self._mode_disclaimer(mode),'advisory':ADVISORY,'optimization':NO_OPTIMIZATION}
    def get_recommendation_detail(self,cid,rid):
        items=[x for x in self.get_campaign_recommendations(cid)['items'] if x['recommendation_id']==str(rid)]
        if not items:raise ValueError('RECOMMENDATION_NOT_FOUND')
        return items[-1]
    def get_recommendation_overview(self):
        mode=self._performance_mode()
        return {
            'items':self.store.list_current(),
            'performance_mode':mode,
            'disclaimer':self._mode_disclaimer(mode),
            'advisory':ADVISORY,
            'optimization':NO_OPTIMIZATION,
        }
