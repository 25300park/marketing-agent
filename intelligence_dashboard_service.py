# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib,json
from datetime import datetime, timezone
from src.foundations.intelligence_dashboard_contracts import *
from intelligence_dashboard_aggregator import collect_dashboard_sources,calculate_freshness,build_data_quality_projection
from intelligence_dashboard_store import IntelligenceDashboardStore

SEV_SCORE={'CRITICAL':100,'HIGH':80,'MEDIUM':60,'LOW':30,'INFO':10}
AUTH_SCORE={'CEO':100,'MARKETING_MANAGER':70,'OPERATOR':40,'NONE':0,'SYSTEM':0}
RISK_SCORE={'HIGH':100,'MEDIUM':70,'LOW':40,'INSUFFICIENT_DATA':20}


def _now_iso(now=None):
    if now:return str(now)
    return datetime.now(timezone.utc).isoformat()

def _hash(parts): return hashlib.sha256('|'.join(str(x) for x in parts).encode()).hexdigest()

def _latest(rows): return rows[-1] if rows else None

def _campaign_scope(rows):
    x=[r for r in rows if r.get('scope_type')=='CAMPAIGN']; return _latest(x)

def _visible_health(values):
    vals=[str(v or '') for v in values if v]
    if not vals:return 'INSUFFICIENT_DATA'
    bad={'UNDERPERFORMING','INEFFICIENT','FAILED','ATTENTION_REQUIRED','UNHEALTHY','CRITICAL_REVIEW'}
    watch={'WATCH','PARTIAL','DECLINING','INSUFFICIENT_DATA'}
    if any(v in bad for v in vals):return 'ATTENTION_REQUIRED'
    if any(v in watch for v in vals):return 'WATCH'
    return 'HEALTHY'

def build_executive_pulse(source_bundle):
    camps=source_bundle.get('campaigns',{}); needing=0; perf=[]; funnel=[]; cost=[]; rec_ready=0; opt_approval=0; opt_verify=0
    for b in camps.values():
        ps=(b['performance'].get('snapshot') or {}); perf.append(ps.get('classification'))
        fs=_campaign_scope(b['funnels'].get('items',[])) or {}; funnel.append(fs.get('classification'))
        cs=_campaign_scope(b['cost_roi'].get('items',[])) or {}; cost.append(cs.get('classification'))
        cur={x['recommendation_id']:x for x in b['recommendations'].get('current',[])}
        for r in b['recommendations'].get('snapshots',[]):
            if cur.get(r['recommendation_id'],{}).get('status',r.get('status'))=='READY_FOR_REVIEW':rec_ready+=1
        for o in b['optimizations'].get('states',[]):
            if o.get('status')=='AWAITING_APPROVAL':opt_approval+=1
            if o.get('status')=='VERIFICATION_REQUIRED':opt_verify+=1
        if _visible_health([ps.get('classification'),fs.get('classification'),cs.get('classification')])!='HEALTHY':needing+=1
    dq=build_data_quality_projection(source_bundle)
    return {'active_campaigns':len(camps),'campaigns_needing_attention':needing,'overall_performance_health':_visible_health(perf),'overall_funnel_health':_visible_health(funnel),'overall_cost_efficiency':_visible_health(cost),'recommendations_ready_for_review':rec_ready,'optimizations_awaiting_approval':opt_approval,'optimizations_awaiting_verification':opt_verify,'data_quality_health':'HEALTHY' if dq['state']=='AVAILABLE' else ('ATTENTION_REQUIRED' if dq['state']=='FAILED' else 'WATCH')}

def build_attention_item(*,campaign_id,attention_type,source_phase,severity,title,summary,source_ref='',evidence_refs=None,requires_human_action=True,required_role='NONE',created_at=None,evidence_version=''):
    validate_attention_type(attention_type);validate_attention_severity(severity)
    item={'campaign_id':str(campaign_id),'attention_type':attention_type,'source_phase':source_phase,'severity':severity,'title':title,'summary':summary,'source_ref':str(source_ref),'evidence_refs':list(evidence_refs or []),'requires_human_action':bool(requires_human_action),'required_role':required_role,'created_at':created_at or _now_iso(),'evidence_version':str(evidence_version or '')}
    item['attention_id']=build_attention_fingerprint(item); return item

def build_attention_fingerprint(item):return _hash([item.get('campaign_id'),item.get('source_phase'),item.get('source_ref'),item.get('attention_type'),item.get('evidence_version')])

def deduplicate_attention_items(items):
    out={}
    for x in items:out.setdefault(build_attention_fingerprint(x),x)
    return list(out.values())

def calculate_attention_priority(item):
    sev=SEV_SCORE.get(item.get('severity'),0);auth=AUTH_SCORE.get(item.get('required_role'),0);risk=RISK_SCORE.get(item.get('risk_level'),0);fresh=100 if item.get('freshness_state')=='STALE' else 40;human=100 if item.get('requires_human_action') else 0
    score=sev*.40+auth*.20+risk*.15+fresh*.15+human*.10
    return {'priority_score':round(score,2),'score_breakdown':{'severity':sev,'authority':auth,'risk':risk,'freshness':fresh,'human_action':human}}

def rank_attention_items(items,limit=TOP_ATTENTION_LIMIT):
    out=[]
    for i in deduplicate_attention_items(items):x=dict(i);x.update(calculate_attention_priority(x));out.append(x)
    out.sort(key=lambda x:(-x['priority_score'],x['attention_id']))
    return out[:int(limit)]

def build_attention_items(source_bundle,now=None):
    items=[]
    for cid,b in source_bundle.get('campaigns',{}).items():
        ps=b['performance'].get('snapshot') or {}
        fresh=calculate_freshness(calculated_at=ps.get('calculated_at'),now=now)
        if ps.get('classification') in {'WATCH','UNDERPERFORMING'}:
            items.append(build_attention_item(campaign_id=cid,attention_type='CAMPAIGN_PERFORMANCE_WARNING',source_phase='5-2',severity='HIGH' if ps.get('classification')=='UNDERPERFORMING' else 'MEDIUM',title='Campaign performance requires review',summary=str(ps.get('classification')),source_ref=ps.get('snapshot_id',''),evidence_refs=[ps.get('snapshot_id')] if ps.get('snapshot_id') else [],required_role='MARKETING_MANAGER',created_at=ps.get('calculated_at'),evidence_version=ps.get('analysis_version')) | {'freshness_state':fresh['freshness_state']})
        fs=_campaign_scope(b['funnels'].get('items',[])) or {}
        if fs.get('bottleneck_state')=='BOTTLENECK':items.append(build_attention_item(campaign_id=cid,attention_type='FUNNEL_BOTTLENECK',source_phase='5-5',severity='HIGH',title='Funnel bottleneck detected',summary=str(fs.get('bottleneck_stage') or 'Unknown stage'),source_ref=fs.get('snapshot_id',''),required_role='MARKETING_MANAGER',evidence_version=fs.get('analysis_version')))
        cs=_campaign_scope(b['cost_roi'].get('items',[])) or {}
        if cs.get('classification') in {'WATCH','INEFFICIENT'}:items.append(build_attention_item(campaign_id=cid,attention_type='COST_EFFICIENCY_WARNING',source_phase='5-6',severity='HIGH' if cs.get('classification')=='INEFFICIENT' else 'MEDIUM',title='Cost efficiency requires review',summary=str(cs.get('classification')),source_ref=cs.get('snapshot_id',''),required_role='MARKETING_MANAGER',evidence_version=cs.get('analysis_version')))
        current={x['recommendation_id']:x for x in b['recommendations'].get('current',[])}
        for r in b['recommendations'].get('snapshots',[]):
            status=current.get(r['recommendation_id'],{}).get('status',r.get('status'))
            if status=='READY_FOR_REVIEW' and r.get('priority_classification') in {'CRITICAL_REVIEW','HIGH'}:
                sev='CRITICAL' if r.get('priority_classification')=='CRITICAL_REVIEW' else 'HIGH'
                x=build_attention_item(campaign_id=cid,attention_type='HIGH_PRIORITY_RECOMMENDATION',source_phase='5-7',severity=sev,title=str(r.get('title') or r.get('recommendation_type')),summary=str(r.get('summary') or ''),source_ref=r.get('recommendation_id',''),required_role=r.get('authority_requirement','MARKETING_MANAGER'),created_at=r.get('created_at'),evidence_version=r.get('analysis_version'));x['risk_level']=r.get('risk_level','LOW');items.append(x)
        for o in b['optimizations'].get('states',[]):
            st=o.get('status'); role=o.get('required_authority') or 'MARKETING_MANAGER'; typ=None;sev='HIGH';title='Optimization requires attention'
            if st=='FAILED':typ='OPTIMIZATION_FAILED';sev='CRITICAL';title='Optimization failed'
            elif st in {'SUPERSEDED','EXPIRED'}:typ='OPTIMIZATION_BLOCKED';title='Optimization blocked'
            elif st=='AWAITING_APPROVAL':typ='APPROVAL_REQUIRED';sev='HIGH' if role=='CEO' else 'MEDIUM';title='Optimization approval required'
            elif st=='VERIFICATION_REQUIRED':typ='VERIFICATION_REQUIRED';sev='HIGH';title='Optimization verification required'
            if typ:items.append(build_attention_item(campaign_id=cid,attention_type=typ,source_phase='5-8',severity=sev,title=title,summary=st,source_ref=o.get('optimization_id',''),required_role=role,created_at=o.get('updated_at'),evidence_version='GOVERNED_OPTIMIZATION/v1'))
    dq=build_data_quality_projection(source_bundle)
    for issue in dq['issues']:items.append(build_attention_item(campaign_id=issue['campaign_id'],attention_type='DATA_QUALITY_WARNING',source_phase='5-9',severity='LOW',title='Data quality review',summary=issue['issue'],source_ref=issue['issue'],required_role='MARKETING_MANAGER',evidence_version=MARKETING_INTELLIGENCE_DASHBOARD_VERSION))
    return rank_attention_items(items)

def build_campaign_portfolio(source_bundle):
    out=[]
    for cid,b in source_bundle.get('campaigns',{}).items():
        p=b['performance'].get('snapshot') or {};f=_campaign_scope(b['funnels'].get('items',[])) or {};c=_campaign_scope(b['cost_roi'].get('items',[])) or {};r=b['recommendations'].get('current',[]);o=b['optimizations'].get('states',[])
        out.append({'campaign_id':cid,'goal':p.get('goal_type','UNKNOWN'),'performance':p.get('classification','INSUFFICIENT_DATA'),'funnel':f.get('classification','INSUFFICIENT_DATA'),'cost':c.get('classification','INSUFFICIENT_DATA'),'recommendation_ready':sum(1 for x in r if x.get('status')=='READY_FOR_REVIEW'),'optimization_attention':sum(1 for x in o if x.get('status') in {'AWAITING_APPROVAL','VERIFICATION_REQUIRED','FAILED','ROLLBACK_REQUIRED'}),'trend':p.get('trend','INSUFFICIENT_DATA')})
    return out

def build_channel_projection(source_bundle):
    out=[]
    for cid,b in source_bundle.get('campaigns',{}).items():
        costs={(x.get('scope_ref')):x for x in b['cost_roi'].get('items',[]) if x.get('scope_type')=='CHANNEL'}
        fun={(x.get('scope_ref')):x for x in b['funnels'].get('items',[]) if x.get('scope_type')=='CHANNEL'}
        for x in b['channels'].get('items',[]):
            c=costs.get(x.get('channel')) or {};f=fun.get(x.get('channel')) or {}
            out.append({'campaign_id':cid,'channel':x.get('channel'),'contribution':x.get('contribution_share'),'effectiveness':x.get('effectiveness_score'),'trend':x.get('trend'),'consistency':x.get('consistency'),'conversion_contribution':(f.get('score_breakdown') or {}).get('conversion_contribution'),'cost_efficiency':c.get('classification'),'roas':c.get('roas'),'data_quality':x.get('data_quality')})
    return out

def build_content_projection(source_bundle):
    out=[]
    for cid,b in source_bundle.get('campaigns',{}).items():
        costs={(x.get('scope_ref')):x for x in b['cost_roi'].get('items',[]) if x.get('scope_type')=='CONTENT'}
        fun={(x.get('scope_ref')):x for x in b['funnels'].get('items',[]) if x.get('scope_type')=='CONTENT'}
        for x in b['contents'].get('items',[]):
            ref=x.get('content_ref');c=costs.get(ref) or {};f=fun.get(ref) or {}
            out.append({'campaign_id':cid,'content_ref':ref,'channel':x.get('channel'),'content_type':x.get('content_type'),'effectiveness':x.get('effectiveness_score'),'contribution':x.get('campaign_contribution'),'trend':x.get('trend'),'longevity':x.get('longevity'),'conversion_contribution':(f.get('score_breakdown') or {}).get('conversion_contribution'),'cost_efficiency':c.get('classification'),'classification':x.get('classification')})
    return out

def build_funnel_projection(source_bundle):return [dict(x,campaign_id=cid) for cid,b in source_bundle.get('campaigns',{}).items() for x in b['funnels'].get('items',[])]
def build_cost_roi_projection(source_bundle):return {'disclaimer':['SIMULATED COST & ROI','NOT ACCOUNTING PROFIT'],'items':[dict(x,campaign_id=cid) for cid,b in source_bundle.get('campaigns',{}).items() for x in b['cost_roi'].get('items',[])]}

def build_recommendation_projection(source_bundle):
    items=[];counts={'CRITICAL_REVIEW':0,'HIGH':0,'MEDIUM':0,'LOW':0,'READY_FOR_REVIEW':0,'ACKNOWLEDGED':0,'DISMISSED':0,'EXPIRED':0}
    for cid,b in source_bundle.get('campaigns',{}).items():
        states={x['recommendation_id']:x for x in b['recommendations'].get('current',[])}
        latest={}
        for x in b['recommendations'].get('snapshots',[]):latest[x['recommendation_id']]=x
        for rid,x in latest.items():
            y=dict(x);y['status']=states.get(rid,{}).get('status',y.get('status'));items.append(y);counts[y.get('priority_classification')]=counts.get(y.get('priority_classification'),0)+1;counts[y['status']]=counts.get(y['status'],0)+1
    pr={'CRITICAL_REVIEW':4,'HIGH':3,'MEDIUM':2,'LOW':1,'INSUFFICIENT_DATA':0}; items.sort(key=lambda x:(-pr.get(x.get('priority_classification'),0),-(x.get('confidence_score') or 0),str(x.get('created_at') or '')),reverse=False)
    return {'counts':counts,'items':items}

def build_optimization_projection(source_bundle):
    groups={k:[] for k in ('AWAITING_APPROVAL','EXECUTION_READY','VERIFICATION_REQUIRED','ROLLBACK_REQUIRED','BLOCKED','FAILED')};items=[]
    for cid,b in source_bundle.get('campaigns',{}).items():
        for x in b['optimizations'].get('states',[]):
            y=dict(x);items.append(y);st=y.get('status')
            if st in groups:groups[st].append(y)
            elif st in {'SUPERSEDED','EXPIRED'}:groups['BLOCKED'].append(y)
    return {'queues':groups,'items':items}

def build_ceo_queue(source_bundle,attention_items):return [x for x in attention_items if x.get('required_role')=='CEO' or x.get('severity')=='CRITICAL']
def build_cmo_queue(source_bundle,attention_items):return [x for x in attention_items if x.get('required_role') in {'MARKETING_MANAGER','NONE'} and x.get('attention_type') not in {'OPTIMIZATION_FAILED'}]

def derive_dashboard_state(source_bundle,projection_errors=None):
    if projection_errors:return 'DEGRADED' if source_bundle.get('campaigns') else 'FAILED'
    if not source_bundle.get('campaigns'):return 'NOT_READY'
    dq=build_data_quality_projection(source_bundle)
    if dq['state']=='FAILED':return 'DEGRADED'
    if dq['state']=='PARTIAL':return 'PARTIAL'
    return 'AVAILABLE'

class IntelligenceDashboardService:
    def __init__(self,base_store,dashboard_store=None):self.base_store=base_store;self.store=dashboard_store or IntelligenceDashboardStore(base_store)
    def build_intelligence_dashboard(self,*,now=None):
        bundle=collect_dashboard_sources(self.base_store);att=build_attention_items(bundle,now=now);state=derive_dashboard_state(bundle)
        freshness=[]
        for cid,b in bundle.get('campaigns',{}).items():
            p=b['performance'].get('snapshot') or {};freshness.append({'campaign_id':cid,**calculate_freshness(calculated_at=p.get('calculated_at'),now=now)})
        return {'dashboard_state':state,'generated_at':_now_iso(now),'version':MARKETING_INTELLIGENCE_DASHBOARD_VERSION,'mode':'SIMULATED INTERNAL INTELLIGENCE','automatic_actions':'NO AUTOMATIC ACTIONS','executive_pulse':build_executive_pulse(bundle),'attention_required':att,'campaigns':build_campaign_portfolio(bundle),'channels':build_channel_projection(bundle),'contents':build_content_projection(bundle),'funnels':build_funnel_projection(bundle),'cost_roi':build_cost_roi_projection(bundle),'recommendations':build_recommendation_projection(bundle),'optimizations':build_optimization_projection(bundle),'ceo_queue':build_ceo_queue(bundle,att),'cmo_queue':build_cmo_queue(bundle,att),'data_quality':build_data_quality_projection(bundle),'freshness':freshness}
    def refresh_intelligence_dashboard(self,*,actor='SYSTEM',now=None):
        self.store.append_audit('DASHBOARD_REFRESH_STARTED',{'actor':actor})
        try:
            d=self.build_intelligence_dashboard(now=now);saved=self.store.append_snapshot(d);self.store.append_audit('DASHBOARD_SNAPSHOT_CREATED',{'snapshot_id':saved['snapshot_id']})
            if d['dashboard_state'] in {'PARTIAL','DEGRADED'}:self.store.append_audit('DASHBOARD_PARTIAL_DATA_DETECTED',{'state':d['dashboard_state']})
            if any(x['freshness_state']=='STALE' for x in d['freshness']):self.store.append_audit('DASHBOARD_STALE_DATA_DETECTED',{})
            for x in d['attention_required']:self.store.append_audit('DASHBOARD_ATTENTION_ITEM_CREATED',{'attention_id':x['attention_id'],'type':x['attention_type']})
            self.store.append_audit('DASHBOARD_REFRESH_COMPLETED',{'state':d['dashboard_state']});return d
        except Exception as exc:self.store.append_audit('DASHBOARD_REFRESH_FAILED',{'error_code':type(exc).__name__});raise
