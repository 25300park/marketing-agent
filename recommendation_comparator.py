# -*- coding: utf-8 -*-
from __future__ import annotations

_POSITIVE={'STRONG','EXCELLENT','EFFICIENT','HEALTHY','IMPROVING','BETTER_THAN_BASELINE','ABOVE_BASELINE','HIGH','EXCEPTIONAL'}
_NEGATIVE={'WEAK','INEFFICIENT','DECLINING','WORSE_THAN_BASELINE','BELOW_BASELINE','BOTTLENECK','WATCH'}


def _direction(item):
    v=str(item.get('classification') or item.get('relative_position') or item.get('trend') or item.get('state') or '').upper()
    if v in _POSITIVE:return 1
    if v in _NEGATIVE:return -1
    return 0


def evaluate_cross_phase_agreement(evidence):
    items=list(evidence or [])
    if not items:return {'agreement':'INSUFFICIENT_DATA','conflict_state':'INSUFFICIENT_DATA','supporting_refs':[],'conflicting_refs':[]}
    dirs=[(_direction(x),x) for x in items];pos=[x for d,x in dirs if d>0];neg=[x for d,x in dirs if d<0]
    refs=lambda xs:[str(x.get('evidence_ref') or x.get('snapshot_id') or x.get('source_phase') or '') for x in xs if str(x.get('evidence_ref') or x.get('snapshot_id') or x.get('source_phase') or '')]
    if pos and neg: conflict='CONFLICTING' if min(len(pos),len(neg))>=2 else 'MIXED';agreement='WEAK'
    elif len(pos)>=3 or len(neg)>=3: conflict='ALIGNED';agreement='STRONG'
    elif len(pos)>=2 or len(neg)>=2: conflict='ALIGNED';agreement='MODERATE'
    elif pos or neg: conflict='ALIGNED';agreement='WEAK'
    else: conflict='INSUFFICIENT_DATA';agreement='INSUFFICIENT_DATA'
    majority=pos if len(pos)>=len(neg) else neg;minority=neg if majority is pos else pos
    return {'agreement':agreement,'conflict_state':conflict,'supporting_refs':refs(majority),'conflicting_refs':refs(minority)}
