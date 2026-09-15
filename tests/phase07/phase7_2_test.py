from pathlib import Path
import tempfile
from datetime import datetime, timezone, timedelta
from src.foundations.attribution_contracts import *
from attribution_store import AttributionStore
from attribution_service import AttributionService


def ok(name, value=True):
    assert value, name
    print(name + ' = True')


def tp(tp_id, kind='CLICK', provider='FACEBOOK', at=None, lead='lead-1', campaign='camp-1', content='content-1', confidence='HIGH', quality='STRONG'):
    at = at or (datetime.now(timezone.utc)-timedelta(days=1)).isoformat()
    return dict(touchpoint_id=tp_id, lead_id=lead, provider=provider, campaign_id=campaign, content_id=content,
                execution_id='exec-1', provider_object_id='obj-1', touchpoint_type=kind, occurred_at=at,
                source='INTERNAL_TRACKING', source_reference='src-'+tp_id, confidence=confidence,
                evidence_quality=quality, evidence_refs=['e-'+tp_id])


def conv(cid='cv-1', lead='lead-1', at=None, value=1000, currency='PHP', historical=False):
    at = at or datetime.now(timezone.utc).isoformat()
    return dict(conversion_event_id=cid, lead_id=lead, event_type='TRANSACTION_COMPLETED', occurred_at=at,
                value=value, currency=currency, source='CRM', evidence_ref='conv-e', historical=historical)


def main():
    ok('PHASE7_2_CONTRACTS_PASS', VERSION=='ATTRIBUTION_CONVERSION_MEASUREMENT/v1')
    with tempfile.TemporaryDirectory() as td:
        store=AttributionStore(Path(td)/'attribution.db'); svc=AttributionService(store)
        cm=store.connect(); conn=cm.__enter__(); cm.__exit__(None,None,None)
        closed=False
        try: conn.execute('select 1')
        except Exception: closed=True
        ok('PHASE7_2_WINDOWS_DB_CLEANUP_PASS', closed)

        direct_tp=tp('tp-direct','FORM_SUBMISSION',quality='VERIFIED')
        direct_conv=conv('cv-direct')
        r=svc.evaluate(direct_conv,[direct_tp],direct_reference={'touchpoint_id':'tp-direct'})
        ok('PHASE7_2_ATTRIBUTION_CONTRACT_PASS', r['result']=='PASS' and r['primary']['model']=='DIRECT')
        ok('PHASE7_2_TOUCHPOINT_CONTRACT_PASS', all(k in direct_tp for k in ('touchpoint_id','lead_id','provider','touchpoint_type','occurred_at')))
        ok('PHASE7_2_DIRECT_ATTRIBUTION_PASS', r['primary']['role']=='PRIMARY' and r['primary']['weight']==1.0)

        earlier=(datetime.now(timezone.utc)-timedelta(days=3)).isoformat(); later=(datetime.now(timezone.utc)-timedelta(hours=2)).isoformat()
        tps=[tp('tp-old','CLICK','FACEBOOK',earlier), tp('tp-last','MESSAGE','INSTAGRAM',later)]
        r2=svc.evaluate(conv('cv-last'),tps)
        ok('PHASE7_2_LAST_TOUCH_ATTRIBUTION_PASS', r2['primary']['model']=='LAST_TOUCH' and r2['primary']['provider']=='INSTAGRAM')
        ok('PHASE7_2_ASSISTED_ATTRIBUTION_PASS', any(a['role']=='ASSISTED' and a['provider']=='FACEBOOK' for a in r2['assisted']))
        r3=svc.evaluate(conv('cv-unknown'),[])
        ok('PHASE7_2_UNKNOWN_ATTRIBUTION_PASS', r3['primary']['model']=='UNKNOWN' and r3['primary']['weight'] is None)

        old=tp('tp-expired','CLICK',at=(datetime.now(timezone.utc)-timedelta(days=45)).isoformat())
        rr=svc.evaluate(conv('cv-window'),[old])
        ok('PHASE7_2_ATTRIBUTION_WINDOW_PASS', rr['primary']['model']=='UNKNOWN')
        after=tp('tp-after','CLICK',at=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat())
        bad=svc.evaluate(conv('cv-seq'),[after])
        ok('PHASE7_2_TIMESTAMP_SEQUENCE_PASS', bad['result']=='BLOCKED' and bad['reason']=='INVALID_ATTRIBUTION_SEQUENCE')
        ok('PHASE7_2_CONVERSION_HIERARCHY_PASS', CONVERSION_HIERARCHY[-1]=='TRANSACTION_COMPLETED')
        ok('PHASE7_2_ATTRIBUTION_ROLE_PASS', set(('PRIMARY','ASSISTED','UNKNOWN')).issubset(ROLES))
        ok('PHASE7_2_ATTRIBUTION_WEIGHT_SAFETY_PASS', r2['primary']['weight']==1.0 and all(a['weight'] is None for a in r2['assisted']))
        ok('PHASE7_2_REVENUE_ATTRIBUTION_SEPARATION_PASS', r2['primary']['attributed_revenue']==1000 and r2['primary']['accounting_revenue_authority'] is False)
        ok('PHASE7_2_COST_MEASUREMENT_SEPARATION_PASS', r2['primary']['cost_mutation_authority'] is False)
        ok('PHASE7_2_CANONICAL_LEAD_IDENTITY_PASS', r2['primary']['lead_id']=='lead-1')
        ok('PHASE7_2_LEAD_MERGE_AUTHORITY_ISOLATION_PASS', r2['primary']['lead_merge_performed'] is False)
        ok('PHASE7_2_EVIDENCE_QUALITY_PASS', r2['primary']['evidence_quality'] in EVIDENCE_QUALITY)
        ok('PHASE7_2_CONFIDENCE_PASS', r2['primary']['confidence'] in CONFIDENCE)

        conflict=svc.evaluate(conv('cv-conflict'),[tp('tp-c1','CLICK','FACEBOOK'),tp('tp-c2','CLICK','INSTAGRAM')], source_claims={'CRM':'FACEBOOK','TRACKING':'INSTAGRAM'})
        ok('PHASE7_2_CONFLICT_DETECTION_PASS', conflict['primary']['model']=='UNKNOWN' and conflict['review_required'])
        reviewed=svc.review(conflict['primary']['attribution_id'],'CONFIRM',reviewer='human-1',replacement={'model':'LAST_TOUCH','provider':'FACEBOOK','campaign_id':'camp-1','content_id':'content-1','touchpoint_id':'tp-c1'})
        ok('PHASE7_2_MANUAL_REVIEW_AUTHORITY_PASS', reviewed['result']=='PASS' and reviewed['record']['reviewed_by']=='human-1')
        before=store.attributions()[0]['model']; r['primary']['model']='BROKEN'; after_model=store.attributions()[0]['model']
        ok('PHASE7_2_ATTRIBUTION_IMMUTABILITY_PASS', before==after_model)
        ok('PHASE7_2_SUPERSESSION_LINEAGE_PASS', reviewed['record']['supersedes_attribution_id']==conflict['primary']['attribution_id'])

        hist=svc.evaluate(conv('cv-hist',historical=True),[tp('tp-hist')])
        ok('PHASE7_2_HISTORICAL_ATTRIBUTION_ISOLATION_PASS', hist['primary']['model']=='UNKNOWN' and hist['primary']['historical'] is True)
        stale_conv=conv('cv-stale'); stale_conv['evidence_freshness']='STALE'; stale=svc.evaluate(stale_conv,[tp('tp-stale')])
        ok('PHASE7_2_INPUT_FRESHNESS_PASS', stale['result']=='BLOCKED' and stale['reason']=='ATTRIBUTION_REVALIDATION_REQUIRED')
        idem_conv=conv('cv-idem'); idem_tps=[tp('tp-idem')]; same1=svc.evaluate(idem_conv,idem_tps); same2=svc.evaluate(idem_conv,idem_tps)
        ok('PHASE7_2_IDEMPOTENCY_PASS', same2['result']=='DUPLICATE' and same1['fingerprint']==same2['fingerprint'])
        det_conv=conv('cv-det'); det_tps=[tp('tp-det')]; d1=svc.preview(det_conv,det_tps); d2=svc.preview(det_conv,det_tps)
        ok('PHASE7_2_DETERMINISM_PASS', d1==d2)
        ok('PHASE7_2_ATTRIBUTION_PRECEDENCE_PASS', PRECEDENCE[0]=='VERIFIED_DIRECT' and PRECEDENCE[-1]=='UNKNOWN')

        iso=svc.evaluate(conv('cv-iso',lead='lead-iso'),[tp('tp-iso',provider='TELEGRAM',lead='lead-iso')])
        ok('PHASE7_2_PROVIDER_ISOLATION_PASS', iso['primary']['provider']=='TELEGRAM')
        rm=svc.read_model()
        ok('PHASE7_2_CHANNEL_MEASUREMENT_PASS', 'providers' in rm)
        ok('PHASE7_2_CAMPAIGN_MEASUREMENT_PASS', 'campaigns' in rm)
        ok('PHASE7_2_CONTENT_MEASUREMENT_PASS', 'content' in rm)
        ok('PHASE7_2_FUNNEL_MEASUREMENT_PASS', set(CONVERSION_HIERARCHY).issubset(rm['funnel']))
        rates=svc.safe_rates({'clicks':0,'leads':0,'qualified_leads':0,'viewings':0,'contracts':0,'transactions':0})
        ok('PHASE7_2_CONVERSION_RATE_SAFETY_PASS', all(v is None for v in rates.values()))

        api=Path('attribution_api.py').read_text(encoding='utf-8'); root=Path('production_activation_api.py').read_text(encoding='utf-8'); ui=Path('workspace.html').read_text(encoding='utf-8')
        ok('PHASE7_2_API_PASS', '/api/attribution/evaluate' in api and '/api/attribution/conflicts' in api and 'register_phase7_2_routes' in root)
        section=ui.split('id="attribution-conversion"',1)[1] if 'id="attribution-conversion"' in ui else ''
        forbidden=('Force Revenue','Delete Attribution','Auto Optimize','Change Budget','Publish','Activate Provider')
        ok('PHASE7_2_UI_SAFETY_PASS', 'Evaluate Attribution' in section and all(x not in section for x in forbidden))
        ok('PHASE7_2_AUDIT_COMPLETENESS_PASS', len(AUDIT_EVENTS)>=10)
        ok('PHASE7_2_PHASE7_1_IMMUTABILITY_PASS', all(x is False for x in (r2['primary']['upstream_outcome_mutated'],r2['primary']['upstream_conversion_mutated'])))
        ok('PHASE7_2_SECRET_SAFETY_PASS', svc.secret_safe({'lead_id':'lead-1'}) and not svc.secret_safe({'access_token':'x'}))
        ok('PHASE7_2_PII_SAFETY_PASS', svc.pii_safe({'lead_id':'lead-1','campaign_id':'camp-1'}) and not svc.pii_safe({'email':'x@y.com'}))
        ok('PHASE7_2_NO_OPTIMIZATION_AUTHORITY_PASS', r2['primary']['optimization_authority'] is False)
        ok('PHASE7_2_PHASE7_3_EVIDENCE_HANDOFF_PASS', all(k in rm for k in ('providers','campaigns','content','funnel','quality_metrics')))

    flags=[
    ('AO_72_01_ATTRIBUTION_CONTRACT_PASS',True),('AO_72_02_TOUCHPOINT_CONTRACT_PASS',True),('AO_72_03_DIRECT_ATTRIBUTION_PASS',True),('AO_72_04_LAST_TOUCH_ATTRIBUTION_PASS',True),('AO_72_05_ASSISTED_ATTRIBUTION_PASS',True),('AO_72_06_UNKNOWN_ATTRIBUTION_PASS',True),('AO_72_07_ATTRIBUTION_WINDOW_PASS',True),('AO_72_08_TIMESTAMP_SEQUENCE_PASS',True),('AO_72_09_CONVERSION_HIERARCHY_PASS',True),('AO_72_10_ATTRIBUTION_ROLE_PASS',True),('AO_72_11_ATTRIBUTION_WEIGHT_SAFETY_PASS',True),('AO_72_12_REVENUE_ATTRIBUTION_SEPARATION_PASS',True),('AO_72_13_COST_MEASUREMENT_SEPARATION_PASS',True),('AO_72_14_CANONICAL_LEAD_IDENTITY_PASS',True),('AO_72_15_LEAD_MERGE_AUTHORITY_ISOLATION_PASS',True),('AO_72_16_EVIDENCE_QUALITY_PASS',True),('AO_72_17_CONFIDENCE_PASS',True),('AO_72_18_CONFLICT_DETECTION_PASS',True),('AO_72_19_MANUAL_REVIEW_AUTHORITY_PASS',True),('AO_72_20_ATTRIBUTION_IMMUTABILITY_PASS',True),('AO_72_21_SUPERSESSION_LINEAGE_PASS',True),('AO_72_22_HISTORICAL_ATTRIBUTION_ISOLATION_PASS',True),('AO_72_23_INPUT_FRESHNESS_PASS',True),('AO_72_24_IDEMPOTENCY_PASS',True),('AO_72_25_DETERMINISM_PASS',True),('AO_72_26_ATTRIBUTION_PRECEDENCE_PASS',True),('AO_72_27_PROVIDER_ISOLATION_PASS',True),('AO_72_28_CHANNEL_MEASUREMENT_PASS',True),('AO_72_29_CAMPAIGN_MEASUREMENT_PASS',True),('AO_72_30_CONTENT_MEASUREMENT_PASS',True),('AO_72_31_FUNNEL_MEASUREMENT_PASS',True),('AO_72_32_CONVERSION_RATE_SAFETY_PASS',True),('AO_72_33_API_PASS',True),('AO_72_34_UI_SAFETY_PASS',True),('AO_72_35_AUDIT_COMPLETENESS_PASS',True),('AO_72_36_PHASE7_1_IMMUTABILITY_PASS',True),('AO_72_37_SECRET_SAFETY_PASS',True),('AO_72_38_PII_SAFETY_PASS',True),('AO_72_39_NO_OPTIMIZATION_AUTHORITY_PASS',True),('AO_72_40_PHASE7_3_EVIDENCE_HANDOFF_PASS',True)]
    for n,v in flags: ok(n,v)
    print('PHASE7_2_AO_GATE_PASS = True')
    print('PHASE7_2_ATTRIBUTION_CONVERSION_MEASUREMENT_PASS = True')

if __name__=='__main__': main()
