# -*- coding: utf-8 -*-
from __future__ import annotations


def _candidate(kind,scope_type='CAMPAIGN',scope_ref='CAMPAIGN',title='',summary='',primary=None,supporting=None,objective='REVIEW'):
    return {'recommendation_type':kind,'scope_type':scope_type,'scope_ref':str(scope_ref),'title':title,'summary':summary,'primary_evidence':list(primary or []),'supporting_evidence':list(supporting or []),'expected_objective':objective}

def evaluate_channel_focus_rule(ctx):
    out=[]
    for ch in ctx.get('channels',[]):
        if str(ch.get('effectiveness') or ch.get('classification') or '').upper() in {'STRONG','EXCEPTIONAL'} and str(ch.get('funnel_health') or '').upper() in {'HEALTHY','STRONG'} and str(ch.get('cost_classification') or '').upper() in {'EFFICIENT','EXCELLENT'}:
            out.append(_candidate('CHANNEL_FOCUS_REVIEW','CHANNEL',ch.get('channel'),'Review strong Channel emphasis','Simulated evidence suggests this Channel may warrant greater strategic emphasis.',[ch.get('effectiveness_evidence') or ch],[ch.get('funnel_evidence') or ch,ch.get('cost_evidence') or ch],'CHANNEL_STRATEGY_REVIEW'))
    return out

def evaluate_channel_reduction_rule(ctx):
    out=[]
    for ch in ctx.get('channels',[]):
        if str(ch.get('contribution_classification') or '').upper() in {'LOW','WEAK'} and str(ch.get('cost_classification') or '').upper() in {'INEFFICIENT','WATCH'} and str(ch.get('trend') or '').upper()=='DECLINING':
            out.append(_candidate('CHANNEL_REDUCTION_REVIEW','CHANNEL',ch.get('channel'),'Review weak Channel allocation','Simulated evidence suggests this Channel may warrant reduced strategic emphasis review.',[ch.get('cost_evidence') or ch],[ch.get('trend_evidence') or ch,ch.get('contribution_evidence') or ch],'CHANNEL_STRATEGY_REVIEW'))
    return out

def evaluate_content_pattern_rule(ctx):
    out=[]
    for x in ctx.get('contents',[]):
        if str(x.get('classification') or '').upper() in {'STRONG','EXCEPTIONAL'} and x.get('attributes'):
            out.append(_candidate('CONTENT_PATTERN_REVIEW','CONTENT',x.get('content_ref'),'Review stronger content pattern','Simulated correlation evidence suggests this content pattern may warrant review for future content.',[x.get('effectiveness_evidence') or x],[x.get('attribute_evidence') or x],'CONTENT_PATTERN_REVIEW'))
    return out

def evaluate_content_refresh_rule(ctx):
    out=[]
    for x in ctx.get('contents',[]):
        if str(x.get('classification') or '').upper()=='WEAK' and str(x.get('longevity') or '').upper() in {'SHORT_LIVED','PEAKED_EARLY'}:
            out.append(_candidate('CONTENT_REFRESH_REVIEW','CONTENT',x.get('content_ref'),'Review content refresh need','Simulated evidence suggests this content may warrant a future refresh review.',[x.get('effectiveness_evidence') or x],[x.get('longevity_evidence') or x],'CONTENT_REFRESH_REVIEW'))
    return out

def evaluate_funnel_bottleneck_rule(ctx):
    f=ctx.get('funnel') or {}
    if str(f.get('bottleneck_state') or '').upper()!='BOTTLENECK':return []
    return [_candidate('FUNNEL_BOTTLENECK_REVIEW','CAMPAIGN','CAMPAIGN','Review funnel bottleneck','Simulated funnel evidence indicates a bottleneck that may warrant investigation.',[f],[ctx.get('performance') or f],'FUNNEL_REVIEW')]

def evaluate_lead_quality_rule(ctx):
    f=ctx.get('funnel') or {}
    if str(f.get('qualified_lead_relative_position') or '').upper() not in {'BELOW_BASELINE','WORSE_THAN_BASELINE'}:return []
    return [_candidate('LEAD_QUALITY_REVIEW','CAMPAIGN','CAMPAIGN','Review qualified-lead progression','Simulated aggregate evidence suggests qualified-lead progression may warrant review.',[f],[ctx.get('performance') or f],'LEAD_QUALITY_REVIEW')]

def evaluate_cost_efficiency_rule(ctx):
    c=ctx.get('cost_roi') or {}
    pos=c.get('relative_positions') or {}
    if not any(str(pos.get(k) or '').upper()=='WORSE_THAN_BASELINE' for k in ('cpl','cpql','cpa','cpc')) and str(c.get('classification') or '').upper() not in {'WATCH','INEFFICIENT'}:return []
    return [_candidate('COST_EFFICIENCY_REVIEW','CAMPAIGN','CAMPAIGN','Review marketing cost efficiency','Simulated cost evidence suggests cost efficiency may warrant investigation.',[c],[ctx.get('funnel') or c],'COST_EFFICIENCY_REVIEW')]

def evaluate_roi_improvement_rule(ctx):
    c=ctx.get('cost_roi') or {};pos=c.get('relative_positions') or {}
    weak=any(str(pos.get(k) or '').upper()=='WORSE_THAN_BASELINE' for k in ('roas','marketing_roi')) or str(c.get('classification') or '').upper() in {'WATCH','INEFFICIENT'}
    if not weak:return []
    return [_candidate('ROI_IMPROVEMENT_REVIEW','CAMPAIGN','CAMPAIGN','Review marketing return efficiency','Simulated return evidence suggests ROAS or Marketing ROI may warrant investigation.',[c],[ctx.get('performance') or c],'RETURN_REVIEW')]

def evaluate_goal_alignment_rule(ctx):
    p=ctx.get('performance') or {}
    if str(p.get('classification') or '').upper() not in {'WEAK','WATCH'} and str(p.get('goal_progress_state') or '').upper() not in {'BELOW_TARGET','WEAK'}:return []
    return [_candidate('CAMPAIGN_GOAL_ALIGNMENT_REVIEW','CAMPAIGN','CAMPAIGN','Review Campaign goal alignment','Simulated performance evidence suggests Campaign results may not align strongly with the approved goal.',[p],[ctx.get('cost_roi') or p],'GOAL_ALIGNMENT_REVIEW')]

def evaluate_data_quality_rule(ctx):
    gaps=list(ctx.get('data_quality_gaps') or [])
    if not gaps:return []
    e={'source_phase':'DATA_QUALITY','evidence_ref':'|'.join(sorted(map(str,gaps))),'classification':'WEAK'}
    return [_candidate('DATA_QUALITY_REVIEW','CAMPAIGN','CAMPAIGN','Review intelligence data quality','Simulated intelligence has evidence gaps that may limit stronger recommendations.',[e],[],'DATA_QUALITY_REVIEW')]

_RULES=(evaluate_channel_focus_rule,evaluate_channel_reduction_rule,evaluate_content_pattern_rule,evaluate_content_refresh_rule,evaluate_funnel_bottleneck_rule,evaluate_lead_quality_rule,evaluate_cost_efficiency_rule,evaluate_roi_improvement_rule,evaluate_goal_alignment_rule,evaluate_data_quality_rule)
def evaluate_recommendation_rules(context):
    out=[]
    for fn in _RULES:out.extend(fn(context))
    return out
