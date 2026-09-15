import uuid
from datetime import datetime,timezone
from src.foundations.live_outcome_contracts import PROVIDERS,COLLECTION_MODES
from live_outcome_normalizer import normalize_metrics,fingerprint,freshness,secret_safe

DEFAULT_SUPPORT={
'WORDPRESS':{'views','clicks','leads'},
'FACEBOOK':{'impressions','reach','reactions','comments','shares','clicks','views','leads'},
'INSTAGRAM':{'impressions','reach','likes','comments','shares','saves','views'},
'TELEGRAM':{'views','reactions','shares','clicks'},
'YOUTUBE':{'views','likes','comments','shares','clicks'},
'TIKTOK':{'views','likes','comments','shares'},
}
class LiveOutcomeService:
    def __init__(self,store): self.store=store
    def collect(self,ctx):
        provider=ctx.get('provider','').upper()
        if provider not in PROVIDERS: return {'result':'BLOCKED','reason':'UNSUPPORTED_PROVIDER'}
        mode=ctx.get('collection_mode','MANUAL')
        if mode not in COLLECTION_MODES: return {'result':'BLOCKED','reason':'INVALID_COLLECTION_MODE'}
        historical=mode=='BACKFILL'
        lineage='HISTORICAL_IMPORTED' if historical else 'LIVE_EXECUTION_BOUND'
        if not historical:
            if not all(ctx.get(k) for k in ('provider_object_id','execution_id','receipt_id')): return {'result':'BLOCKED','reason':'OUTCOME_OBJECT_BINDING_INVALID'}
            if ctx.get('receipt_provider_object_id') not in (None,ctx.get('provider_object_id')): return {'result':'BLOCKED','reason':'OUTCOME_OBJECT_BINDING_INVALID'}
        if ctx.get('approved_payload_hash') is not None and ctx.get('payload_hash')!=ctx.get('approved_payload_hash'): return {'result':'BLOCKED','reason':'OUTCOME_CONTENT_DRIFT'}
        if ctx.get('approved_asset_hash') is not None and ctx.get('asset_hash')!=ctx.get('approved_asset_hash'): return {'result':'BLOCKED','reason':'OUTCOME_CONTENT_DRIFT'}
        raw=ctx.get('raw_metrics') or {}
        if not secret_safe(raw): return {'result':'BLOCKED','reason':'SECRET_UNSAFE'}
        observed=ctx.get('observed_at') or datetime.now(timezone.utc).isoformat()
        fp=fingerprint(provider,ctx.get('provider_object_id'),ctx.get('observation_window_start'),ctx.get('observation_window_end'),ctx.get('source_reference'))
        metrics=normalize_metrics(raw,DEFAULT_SUPPORT[provider],ctx.get('provenance','DIRECT_PROVIDER'))
        quality='INVALID' if any(v['state']=='INVALID' for v in metrics.values()) else ('PARTIAL' if any(v['state'] in ('UNAVAILABLE','PARTIAL') for v in metrics.values()) else 'COMPLETE')
        row=dict(ctx)
        row.update(outcome_snapshot_id=str(uuid.uuid4()),version='LIVE_OUTCOME_DATA_FOUNDATION/v1',provider=provider,lineage_type=lineage,historical=historical,observed_at=observed,freshness=freshness(observed),data_quality=quality,quality=quality,metrics=metrics,fingerprint=fp,external_publish_performed=False,attribution_performed=False,optimization_authority=False)
        prev=[x for x in self.store.snapshots(provider) if x.get('provider_object_id')==ctx.get('provider_object_id')]
        regress=[]
        if prev:
            pm=prev[-1].get('metrics',{})
            for k,v in metrics.items():
                pv=pm.get(k,{}).get('value'); nv=v.get('value')
                if isinstance(pv,(int,float)) and isinstance(nv,(int,float)) and nv<pv and k in ('impressions','reach','views','likes','comments','shares','saves','clicks'):
                    regress.append(k)
        row['counter_regressions']=regress
        created=self.store.append_snapshot(row)
        if not created: return {'result':'DUPLICATE','reason':'DUPLICATE_OUTCOME_OBSERVATION','fingerprint':fp}
        if regress: self.store.append_event('OUTCOME_COUNTER_REGRESSION_DETECTED',provider,{'metrics':regress,'snapshot':row['outcome_snapshot_id']})
        self.store.append_event('OUTCOME_SNAPSHOT_CREATED',provider,{'snapshot':row['outcome_snapshot_id'],'historical':historical})
        return {'result':'PASS','snapshot':row}
    def record_conversion(self,row):
        self.store.append_conversion(row); return {'result':'PASS'}
    def read_model(self):
        rows=self.store.snapshots(); latest={}
        for r in rows: latest[(r['provider'],r.get('provider_object_id'))]=r
        return {'tracked_objects':len(latest),'providers':{p:sum(1 for (pr,_),v in latest.items() if pr==p) for p in PROVIDERS},'snapshots':list(latest.values())}
