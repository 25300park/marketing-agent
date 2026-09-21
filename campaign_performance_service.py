# -*- coding: utf-8 -*-
from __future__ import annotations
import json, math
from datetime import datetime, timezone
from statistics import median
from src.foundations.campaign_performance_contracts import GOAL_KPI_MAPPING,TEMPLATE_GOAL_GUIDANCE,ANALYSIS_VERSION,validate_goal_type

TARGET_KEYS={
    'AWARENESS':(('target_reach','reach'),('reach_target','reach')),
    'ENGAGEMENT':(('target_engagement_rate','engagement_rate'),('engagement_rate_target','engagement_rate')),
    'TRAFFIC':(('target_clicks','clicks'),('clicks_target','clicks'),('target_ctr','ctr'),('ctr_target','ctr')),
    'LEAD_GENERATION':(('target_leads','leads'),('leads_target','leads')),
    'CONVERSION':(('target_conversions','conversions'),('conversions_target','conversions')),
}

def _as_dict(value):
    if isinstance(value,dict): return value
    if isinstance(value,str):
        try:
            out=json.loads(value); return out if isinstance(out,dict) else {}
        except Exception: return {}
    return {}

def resolve_goal_type(campaign, brief=None):
    brief=brief or {}
    candidates=[brief.get('goal_type'),brief.get('goal'),campaign.get('goal_type'),campaign.get('goal')]
    meta=_as_dict(campaign.get('metadata'))
    candidates.extend([meta.get('goal_type'),meta.get('goal')])
    for value in candidates:
        if not value: continue
        normalized=str(value).strip().upper().replace(' ','_').replace('-','_')
        aliases={'LEADS':'LEAD_GENERATION','LEAD':'LEAD_GENERATION','SALES':'CONVERSION','AWARENESS_CAMPAIGN':'AWARENESS'}
        normalized=aliases.get(normalized,normalized)
        if normalized in GOAL_KPI_MAPPING: return normalized
    success=_as_dict(brief.get('success_metrics'))
    success_keys={str(k).lower() for k in success}
    if success_keys & {'target_conversions','conversions_target','conversion_rate','cpa'}: return 'CONVERSION'
    if success_keys & {'target_leads','leads_target','leads','qualified_leads','cpl'}: return 'LEAD_GENERATION'
    if success_keys & {'target_clicks','clicks_target','target_ctr','ctr_target','clicks','ctr'}: return 'TRAFFIC'
    if success_keys & {'target_engagement_rate','engagement_rate_target','engagements','engagement_rate'}: return 'ENGAGEMENT'
    if success_keys & {'target_reach','reach_target','reach','impressions','views'}: return 'AWARENESS'
    objective=str(brief.get('objective') or campaign.get('objective') or '').lower()
    if any(x in objective for x in ('lead','inquiry')): return 'LEAD_GENERATION'
    if any(x in objective for x in ('conversion','sale','contract')): return 'CONVERSION'
    if any(x in objective for x in ('traffic','click','visit')): return 'TRAFFIC'
    if any(x in objective for x in ('engagement','engage')): return 'ENGAGEMENT'
    if any(x in objective for x in ('awareness','reach','visibility')): return 'AWARENESS'
    template_title=str(brief.get('template_title') or campaign.get('template_title') or meta.get('template_title') or '').strip().upper()
    if template_title in TEMPLATE_GOAL_GUIDANCE: return TEMPLATE_GOAL_GUIDANCE[template_title][0]
    raise ValueError('CAMPAIGN_GOAL_NOT_RESOLVED')

def resolve_goal_target(goal_type, brief=None):
    goal_type=validate_goal_type(goal_type); brief=brief or {}
    for key,metric in TARGET_KEYS[goal_type]:
        value=brief.get(key)
        if value in (None,''): continue
        try: target=float(value)
        except (TypeError,ValueError): continue
        if target>0: return {'status':'DEFINED','metric':metric,'target':target,'target_key':key}
    success=_as_dict(brief.get('success_metrics'))
    for key,metric in TARGET_KEYS[goal_type]:
        value=success.get(key)
        if value in (None,''): continue
        try: target=float(value)
        except (TypeError,ValueError): continue
        if target>0: return {'status':'DEFINED','metric':metric,'target':target,'target_key':key}
    return {'status':'TARGET_NOT_DEFINED','metric':None,'target':None,'target_key':None}

def resolve_goal_kpis(goal_type,campaign_kpi_snapshot):
    goal_type=validate_goal_type(goal_type); mapping=GOAL_KPI_MAPPING[goal_type]
    kpis=(campaign_kpi_snapshot or {}).get('kpis',campaign_kpi_snapshot or {})
    def item(name):
        raw=kpis.get(name)
        if isinstance(raw,dict): return {'name':name,'value':raw.get('value'),'availability':raw.get('availability','AVAILABLE')}
        if raw is None: return {'name':name,'value':None,'availability':'INSUFFICIENT_DATA'}
        return {'name':name,'value':float(raw),'availability':'AVAILABLE'}
    return {'primary':item(mapping['primary']),'secondary':[item(n) for n in mapping['secondary']]}

def calculate_goal_progress(*,actual,target):
    if target is None: return {'value':None,'status':'TARGET_NOT_DEFINED'}
    if actual is None: return {'value':None,'status':'INSUFFICIENT_DATA'}
    target=float(target)
    if target<=0: return {'value':None,'status':'INSUFFICIENT_DATA'}
    return {'value':float(actual)/target,'status':'AVAILABLE'}

def _score_input(component):
    if not component or component.get('available') is False: return None
    value=component.get('score')
    if value is None: return None
    return max(0.0,min(100.0,float(value)))

def calculate_performance_score(*,primary_component,secondary_components,goal_progress,data_quality,analysis_version=ANALYSIS_VERSION):
    if analysis_version!=ANALYSIS_VERSION: raise ValueError('PERFORMANCE_ANALYSIS_VERSION_UNSUPPORTED')
    secondary_scores=[_score_input(x) for x in (secondary_components or [])]; secondary_scores=[x for x in secondary_scores if x is not None]
    gp=None
    if goal_progress and goal_progress.get('status')=='AVAILABLE' and goal_progress.get('value') is not None:
        gp=max(0.0,min(100.0,float(goal_progress['value'])*100.0))
    quality_score=None
    if data_quality:
        if data_quality.get('score') is not None: quality_score=max(0.0,min(100.0,float(data_quality['score'])))
        elif data_quality.get('valid_ratio') is not None: quality_score=max(0.0,min(100.0,float(data_quality['valid_ratio'])*100.0))
    components={
        'primary':(_score_input(primary_component),0.50),
        'secondary':((sum(secondary_scores)/len(secondary_scores)) if secondary_scores else None,0.25),
        'goal':(gp,0.20),
        'quality':(quality_score,0.05),
    }
    available={k:v for k,v in components.items() if v[0] is not None}
    total_weight=sum(v[1] for v in available.values())
    if total_weight<=0:
        return {'score':None,'analysis_version':analysis_version,'breakdown':{},'normalized_weights':{},'unavailable_components':list(components)}
    weights={k:v[1]/total_weight for k,v in available.items()}
    score=sum(available[k][0]*weights[k] for k in available)
    return {
        'score':round(score,4),'analysis_version':analysis_version,
        'breakdown':{k:round(v[0]*weights[k],4) for k,v in available.items()},
        'raw_component_scores':{k:v[0] for k,v in available.items()},
        'normalized_weights':weights,
        'unavailable_components':[k for k,v in components.items() if v[0] is None],
    }

def classify_performance(score,*,sufficient_data=True):
    if not sufficient_data or score is None: return 'INSUFFICIENT_DATA'
    s=float(score)
    if s>=90: return 'EXCEEDING'
    if s>=70: return 'ON_TRACK'
    if s>=50: return 'WATCH'
    return 'UNDERPERFORMING'

def calculate_trend(daily_values,*,analysis_version=ANALYSIS_VERSION):
    if analysis_version!=ANALYSIS_VERSION: raise ValueError('PERFORMANCE_ANALYSIS_VERSION_UNSUPPORTED')
    values=[float(x) for x in daily_values if x is not None and math.isfinite(float(x))]
    if len(values)<4: return 'INSUFFICIENT_DATA'
    mid=len(values)//2; earlier=median(values[:mid]); later=median(values[mid:])
    if earlier==0:
        if later==0: return 'STABLE'
        return 'IMPROVING'
    delta=(later-earlier)/abs(earlier)
    if delta>=0.05: return 'IMPROVING'
    if delta<=-0.05: return 'DECLINING'
    return 'STABLE'

class CampaignPerformanceService:
    def __init__(self,base_store,metric_store,performance_store,campaign_store=None):
        self.base_store=base_store; self.metric_store=metric_store; self.performance_store=performance_store; self.campaign_store=campaign_store or base_store
    def get_state(self,campaign_id): return self.performance_store.get_state(campaign_id)
    @staticmethod
    def _source_mode(source_type):
        value=str(source_type or 'SIMULATED').upper()
        return value if value in {'REAL','IMPORTED','SIMULATED','DERIVED'} else 'UNKNOWN'

    @classmethod
    def _source_disclaimer(cls,source_type):
        mode=cls._source_mode(source_type)
        return 'NOT REAL MARKETING PERFORMANCE' if mode=='SIMULATED' else 'SOURCE-BOUND MARKETING PERFORMANCE'

    def _metric_source_type(self,campaign_id):
        events=self.metric_store.list_metric_events(campaign_id=campaign_id)
        source_types=sorted({
            str(e.get('source_type') or '').upper()
            for e in events
            if str(e.get('source_type') or '').strip()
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

    def _campaign(self,campaign_id):
        campaign=self.base_store.get_campaign(campaign_id) if hasattr(self.base_store,'get_campaign') else None
        if campaign is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        return campaign
    def _brief(self,campaign_id):
        if hasattr(self.base_store,'_connect'):
            try:
                with self.base_store._connect() as conn:
                    row=conn.execute("SELECT * FROM marketing_campaign_briefs WHERE campaign_id=? ORDER BY version DESC LIMIT 1",(str(campaign_id),)).fetchone()
                if row: return dict(row)
            except Exception: pass
        campaign=self._campaign(campaign_id); meta=_as_dict(campaign.get('metadata')); return _as_dict(meta.get('brief'))
    def _latest_kpi_snapshot(self,campaign_id):
        with self.metric_store._connect() as conn:
            row=conn.execute('SELECT * FROM marketing_campaign_kpi_snapshots WHERE campaign_id=? ORDER BY calculated_at DESC LIMIT 1',(str(campaign_id),)).fetchone()
        if not row: return None
        d=dict(row); d['kpis']=json.loads(d.pop('snapshot_json')); return d
    def _latest_campaign_metrics(self,campaign_id):
        events=self.metric_store.list_metric_events(campaign_id=campaign_id); out={}
        for e in events: out[e['metric_type']]=float(out.get(e['metric_type'],0))+float(e['metric_value'])
        return out
    def _daily_primary_values(self,campaign_id,primary_kpi):
        from marketing_kpi_service import MarketingKPIService
        with self.metric_store._connect() as conn:
            rows=conn.execute("SELECT scope_key,snapshot_json FROM marketing_metric_snapshots WHERE campaign_id=? AND dimension='DAILY' ORDER BY scope_key,calculated_at",(str(campaign_id),)).fetchall()
        values=[]; service=MarketingKPIService()
        seen={}
        for row in rows: seen[row['scope_key']]=json.loads(row['snapshot_json'])
        for day in sorted(seen):
            metrics=seen[day]
            if primary_kpi in metrics: values.append(float(metrics[primary_kpi]))
            else:
                item=service.calculate(metrics).get(primary_kpi,{})
                values.append(item.get('value') if item.get('availability')=='AVAILABLE' else None)
        return values
    def _template_version_id(self,campaign_id):
        if hasattr(self.campaign_store,'get_campaign_template_pin'):
            try:
                pin=self.campaign_store.get_campaign_template_pin(campaign_id) or {}; return str(pin.get('template_version_id') or '')
            except Exception: return ''
        return ''
    @staticmethod
    def _relative_score(current,baseline,*,lower_is_better=False):
        if current is None or baseline is None: return None
        current=float(current); baseline=float(baseline)
        if baseline<=0: return None
        ratio=(baseline/current) if lower_is_better and current>0 else (current/baseline)
        return max(0.0,min(100.0,70.0*ratio))
    def _actual_for_metric(self,metric,kpi_snapshot,metric_totals):
        if metric in metric_totals: return metric_totals.get(metric)
        return ((kpi_snapshot or {}).get('kpis') or {}).get(metric,{}).get('value')
    def _quality(self,campaign_id):
        events=self.metric_store.list_metric_events(campaign_id=campaign_id)
        if not events: return {'valid_ratio':None,'sufficient':False}
        valid=sum(1 for e in events if e.get('quality')=='VALID')
        return {'valid_ratio':valid/len(events),'sufficient':valid>0}
    def analyze_campaign(self,campaign_id,*,calculated_at=None):
        campaign=self._campaign(campaign_id)
        intelligence=self.metric_store.get_state(campaign_id)
        if intelligence.get('state')!='AVAILABLE': self.performance_store.set_state(campaign_id,'NOT_READY'); raise ValueError('PERFORMANCE_INTELLIGENCE_NOT_READY')
        kpi_snapshot=self._latest_kpi_snapshot(campaign_id)
        if not kpi_snapshot: self.performance_store.set_state(campaign_id,'NOT_READY'); raise ValueError('PERFORMANCE_KPI_SNAPSHOT_REQUIRED')
        self.performance_store.set_state(campaign_id,'READY'); self.performance_store.set_state(campaign_id,'ANALYZING'); self.performance_store.append_audit(campaign_id,'CAMPAIGN_ANALYSIS_STARTED',{'analysis_version':ANALYSIS_VERSION})
        try:
            brief=self._brief(campaign_id); goal=resolve_goal_type(campaign,brief); target=resolve_goal_target(goal,brief); metrics=self._latest_campaign_metrics(campaign_id); combined_kpis={'kpis':dict(kpi_snapshot.get('kpis') or {})}; combined_kpis['kpis'].update({k:{'value':v,'availability':'AVAILABLE'} for k,v in metrics.items()}); goal_kpis=resolve_goal_kpis(goal,combined_kpis)
            actual_target=self._actual_for_metric(target.get('metric'),kpi_snapshot,metrics) if target.get('metric') else None
            progress=calculate_goal_progress(actual=actual_target,target=target.get('target'))
            primary=goal_kpis['primary']; template_version=self._template_version_id(campaign_id)
            provisional={'campaign_id':str(campaign_id),'goal_type':goal,'primary_kpi':primary['name'],'primary_kpi_value':primary.get('value'),'source_type':self._metric_source_type(campaign_id),'metric_definition_version':kpi_snapshot.get('definition_version','v1'),'analysis_version':ANALYSIS_VERSION,'template_version_id':template_version,'calculated_at':calculated_at or datetime.now(timezone.utc).isoformat()}
            history=self.performance_store.list_snapshots()
            from campaign_performance_comparator import compare_previous_campaign,historical_median_baseline
            prev=compare_previous_campaign(provisional,history)
            same_goal=historical_median_baseline(provisional,history,comparison_type='SAME_GOAL')
            same_template=historical_median_baseline(provisional,history,comparison_type='SAME_TEMPLATE') if template_version else {'comparison_type':'SAME_TEMPLATE','status':'INSUFFICIENT_BASELINE','baseline_value':None}
            baseline=prev.get('baseline_value') if prev.get('status')=='AVAILABLE' else same_goal.get('baseline_value')
            primary_score=self._relative_score(primary.get('value'),baseline)
            if primary_score is None and progress.get('status')=='AVAILABLE': primary_score=min(100.0,float(progress['value'])*100.0)
            secondary_components=[]
            for sec in goal_kpis['secondary']:
                lower=sec['name'] in {'cpl','cpa'}
                secondary_components.append({'score':self._relative_score(sec.get('value'),None,lower_is_better=lower),'name':sec['name']})
            quality=self._quality(campaign_id)
            score=calculate_performance_score(primary_component={'score':primary_score},secondary_components=secondary_components,goal_progress=progress,data_quality=quality)
            sufficient=score.get('score') is not None and quality.get('sufficient',False)
            classification=classify_performance(score.get('score'),sufficient_data=sufficient)
            trend=calculate_trend(self._daily_primary_values(campaign_id,primary['name']))
            chosen_baseline=prev if prev.get('status')=='AVAILABLE' else same_goal
            snapshot={**provisional,'performance_score':score.get('score'),'classification':classification,'trend':trend,'secondary_kpis':goal_kpis['secondary'],'goal_target':target.get('target'),'goal_actual':actual_target,'goal_progress':progress.get('value'),'target_status':target.get('status'),'baseline_type':chosen_baseline.get('comparison_type','NONE'),'baseline_value':chosen_baseline.get('baseline_value'),'comparison_delta':chosen_baseline.get('comparison_delta'),'score_breakdown':score}
            saved=self.performance_store.append_snapshot(snapshot)
            for comp in (prev,same_goal,same_template):
                row={'campaign_id':str(campaign_id),**comp,'source_type':provisional['source_type'],'metric_definition_version':provisional['metric_definition_version'],'analysis_version':ANALYSIS_VERSION}
                self.performance_store.append_comparison(row)
                if comp.get('comparison_type') in {'SAME_GOAL','SAME_TEMPLATE'}: self.performance_store.append_audit(campaign_id,'BASELINE_CALCULATED',{'comparison_type':comp.get('comparison_type'),'status':comp.get('status'),'sample_size':comp.get('sample_size',0)})
            self.performance_store.set_state(campaign_id,'AVAILABLE'); self.performance_store.append_audit(campaign_id,'CAMPAIGN_ANALYSIS_COMPLETED',{'snapshot_id':saved['snapshot_id']})
            return self.get_campaign_performance(campaign_id)
        except Exception as exc:
            self.performance_store.set_state(campaign_id,'FAILED',last_error=str(exc)); self.performance_store.append_audit(campaign_id,'CAMPAIGN_ANALYSIS_FAILED',{'error_code':type(exc).__name__}); raise
    def reanalyze_campaign(self,campaign_id,*,calculated_at=None): return self.analyze_campaign(campaign_id,calculated_at=calculated_at)
    def get_campaign_performance(self,campaign_id):
        snap=self.performance_store.latest_snapshot(campaign_id)
        mode=self._source_mode((snap or {}).get('source_type'))
        return {
            'campaign_id':str(campaign_id),
            'state':self.performance_store.get_state(campaign_id),
            'snapshot':snap,
            'performance_mode':mode,
            'disclaimer':self._source_disclaimer(mode),
            'external_delivery':'NO_EXTERNAL_DELIVERY',
        }

    def get_campaign_trend(self,campaign_id):
        snap=self.performance_store.latest_snapshot(campaign_id)
        mode=self._source_mode((snap or {}).get('source_type'))
        return {
            'campaign_id':str(campaign_id),
            'trend':snap.get('trend') if snap else 'INSUFFICIENT_DATA',
            'performance_mode':mode,
            'disclaimer':self._source_disclaimer(mode),
        }

    def get_campaign_comparison(self,campaign_id):
        snap=self.performance_store.latest_snapshot(campaign_id)
        mode=self._source_mode((snap or {}).get('source_type'))
        baseline=(
            'SIMULATED INTERNAL BASELINE'
            if mode=='SIMULATED'
            else 'SOURCE-BOUND INTERNAL BASELINE'
        )
        return {
            'campaign_id':str(campaign_id),
            'items':self.performance_store.list_comparisons(campaign_id),
            'baseline_label':baseline,
            'performance_mode':mode,
            'disclaimer':self._source_disclaimer(mode),
        }

    def get_performance_overview(self):
        latest={}
        for row in self.performance_store.list_snapshots():
            latest[row['campaign_id']]=row
        counts={
            k:0
            for k in (
                'UNDERPERFORMING',
                'ON_TRACK',
                'OUTPERFORMING',
                'INSUFFICIENT_DATA',
            )
        }
        for row in latest.values():
            classification=row.get(
                'classification',
                'INSUFFICIENT_DATA',
            )
            counts[classification]=counts.get(
                classification,
                0,
            )+1

        source_types=sorted({
            self._source_mode(row.get('source_type'))
            for row in latest.values()
        })

        if not source_types:
            mode='SIMULATED'
        elif len(source_types)==1:
            mode=source_types[0]
        elif 'REAL' in source_types:
            mode='REAL'
        elif 'IMPORTED' in source_types:
            mode='IMPORTED'
        elif 'DERIVED' in source_types:
            mode='DERIVED'
        else:
            mode='SIMULATED'

        return {
            'total_analyzed_campaigns':len(latest),
            'classification_counts':counts,
            'performance_mode':mode,
            'source_types':source_types,
            'disclaimer':self._source_disclaimer(mode),
        }
