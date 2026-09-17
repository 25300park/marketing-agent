# -*- coding: utf-8 -*-
import time,uuid,json
from src.foundations.production_health_contracts import *
from production_health_normalizer import *
class ProductionHealthService:
    SECRET_KEYS={'access_token','refresh_token','client_secret','authorization','api_key','bot_token','password','raw_response','raw_provider_response'}
    def __init__(self,store,*,fresh_seconds=900,aging_seconds=3600):self.store=store;self.fresh_seconds=int(fresh_seconds);self.aging_seconds=int(aging_seconds)
    def _provider(self,p):
        x=str(p or '').upper()
        if x not in SUPPORTED_PROVIDERS:raise ValueError('PRODUCTION_HEALTH_PROVIDER_UNSUPPORTED')
        return x
    @classmethod
    def _safe(cls,d):
        out={}
        for k,v in dict(d or {}).items():
            if str(k).lower() in cls.SECRET_KEYS:continue
            out[k]=v
        return out
    def record_snapshot(self,provider,*,credential_health,provider_health,identity_health,capability_health,checked_at=None,valid_until=None,credential_reference='',safe_details=None,source='PROBE',evidence_refs=None):
        p=self._provider(provider);checked=float(checked_at if checked_at is not None else time.time());valid=float(valid_until if valid_until is not None else checked+self.fresh_seconds)
        row={'snapshot_id':'PHS-'+uuid.uuid4().hex,'credential_health':normalize_credential_health(credential_health),'provider_health':normalize_provider_health(provider_health),'identity_health':normalize_identity_health(identity_health),'capability_health':normalize_capability_health(capability_health),'checked_at':checked,'valid_until':valid,'credential_reference':str(credential_reference or ''),'source':str(source or 'PROBE'),'evidence_refs':list(evidence_refs or []),'safe_details':self._safe(safe_details or {})}
        ev=self.store.append(p,'SNAPSHOT',status='RECORDED',**row);row['evidence_id']=ev['evidence_id'];row['provider']=p
        self.store.audit(p,'HEALTH_CHECK_COMPLETED',snapshot_id=row['snapshot_id'])
        return row
    def latest_snapshot(self,p):return self.store.latest(self._provider(p),'SNAPSHOT')
    def snapshot_freshness(self,snapshot,now=None):
        if not snapshot:return 'STALE'
        n=float(now if now is not None else time.time());checked=float(snapshot.get('checked_at') or 0);valid=float(snapshot.get('valid_until') or 0)
        if valid and n>valid:return 'STALE'
        age=max(0,n-checked)
        if age<=self.fresh_seconds:return 'FRESH'
        if age<=self.aging_seconds:return 'AGING'
        return 'STALE'
    def production_eligibility(self,provider,*,global_state,provider_state,now=None):
        p=self._provider(provider);s=self.latest_snapshot(p);fresh=self.snapshot_freshness(s,now);reasons=[]
        if not s:reasons.append('NO_HEALTH_SNAPSHOT')
        else:
            for k,need in [('credential_health','HEALTHY'),('provider_health','HEALTHY'),('identity_health','VALID'),('capability_health','AVAILABLE')]:
                if s.get(k)!=need:reasons.append(str(s.get(k) or 'UNKNOWN'))
        if fresh!='FRESH':reasons.append(fresh)
        if global_state!='PRODUCTION_ENABLED':reasons.append(str(global_state))
        if provider_state!='PRODUCTION_ACTIVE':reasons.append(str(provider_state))
        state='ELIGIBLE' if not reasons else 'BLOCKED'
        return {'provider':p,'state':state,'eligible':state=='ELIGIBLE','reasons':reasons,'freshness':fresh,'snapshot_id':(s or {}).get('snapshot_id','')}
    def evaluate_credential_expiry(self,*,expires_at,now=None,warning_seconds=604800):
        n=float(now if now is not None else time.time());rem=float(expires_at)-n;state='EXPIRED' if rem<=0 else ('EXPIRING_SOON' if rem<=warning_seconds else 'HEALTHY');return {'state':state,'remaining_seconds':rem}
    def detect_credential_rotation(self,previous_reference,current_reference):
        r=bool(previous_reference and current_reference and previous_reference!=current_reference)
        if r:self.store.audit('SYSTEM','CREDENTIAL_ROTATED',previous_reference=str(previous_reference),current_reference=str(current_reference))
        return {'rotated':r,'reverification_required':r,'production_eligible':False if r else None}
    def detect_scope_drift(self,expected,current):
        e=set(expected or []);c=set(current or []);d=not e.issubset(c)
        if d:self.store.audit('SYSTEM','SCOPE_DRIFT_DETECTED',expected=sorted(e),current=sorted(c))
        return {'drifted':d,'missing_scopes':sorted(e-c)}
    def detect_identity_drift(self,expected,current):
        d=bool(expected and current and expected!=current)
        if d:self.store.audit('SYSTEM','IDENTITY_DRIFT_DETECTED',expected=str(expected),current=str(current))
        return {'drifted':d}
    def detect_configuration_drift(self,approved,current):
        a=self._safe(approved or {});c=self._safe(current or {});d=a!=c
        if d:self.store.audit('SYSTEM','CONFIGURATION_DRIFT_DETECTED',approved=a,current=c)
        return {'drifted':d}
    def classify_failure(self,state,*,consecutive_failures=1):
        s=str(state or '').upper();n=int(consecutive_failures);sev='INFO' if n<=0 else ('WARNING' if n<3 else ('HIGH' if n<5 else 'CRITICAL'))
        if s in {'REVOKED','EXPIRED','IDENTITY_DRIFT','AUTH_FAILURE'} and n>=5:sev='CRITICAL'
        return {'state':s,'severity':sev,'consecutive_failures':n,'suspension_recommended':n>=5 or s in {'REVOKED','EXPIRED','IDENTITY_DRIFT'}}
    def record_health_transition(self,provider,state,*,at=None):return self.store.append(self._provider(provider),'HEALTH_TRANSITION',status=str(state).upper(),transition_state=str(state).upper(),at=float(at if at is not None else time.time()))
    def detect_flapping(self,provider,*,window_seconds=900,now=None):
        n=float(now if now is not None else time.time());rows=[x for x in self.store.evidence(self._provider(provider)) if x.get('kind')=='HEALTH_TRANSITION' and n-float(x.get('at') or 0)<=window_seconds];states=[x.get('transition_state') for x in rows];changes=sum(1 for a,b in zip(states,states[1:]) if a!=b);f=changes>=3
        if f:self.store.audit(provider,'HEALTH_FLAPPING_DETECTED',changes=changes,window_seconds=window_seconds)
        return {'flapping':f,'changes':changes,'state':'DEGRADED' if f else 'STABLE'}
    @staticmethod
    def rate_quota_policy(state):return {'state':str(state or '').upper(),'immediate_retry_allowed':False,'fresh_health_required':True,'authority_recheck_required':True}
    def pre_execution_health_gate(self,provider,*,global_state,provider_state,now=None):
        r=self.production_eligibility(provider,global_state=global_state,provider_state=provider_state,now=now);r['health_recheck_required']=r.get('freshness')!='FRESH';return r
    @staticmethod
    def post_failure_probe_plan(failure):
        f=str(failure or '').upper();m={'AUTH_FAILURE':['CREDENTIAL'],'REVOKED':['CREDENTIAL'],'PERMISSION_FAILURE':['CAPABILITY'],'TARGET_UNAVAILABLE':['IDENTITY'],'IDENTITY_DRIFT':['IDENTITY'],'RATE_LIMITED':['PROVIDER'],'QUOTA_LIMITED':['PROVIDER'],'UNAVAILABLE':['PROVIDER'],'PROCESSING_FAILURE':['PROVIDER']};return {'failure':f,'probes':m.get(f,['PROVIDER'])}
    def suspension_recommendation(self,provider,*,now=None):
        s=self.latest_snapshot(provider) or {};reasons=[]
        if s.get('credential_health') in {'REVOKED','EXPIRED','INVALID','AUTH_FAILURE'}:reasons.append(s.get('credential_health'))
        if s.get('identity_health')=='DRIFTED':reasons.append('IDENTITY_DRIFT')
        if s.get('capability_health')=='UNAVAILABLE':reasons.append('CAPABILITY_UNAVAILABLE')
        r=bool(reasons)
        if r:self.store.audit(provider,'SUSPENSION_RECOMMENDED',reasons=reasons)
        return {'recommended':r,'reasons':reasons}
    def recovery_verify(self,provider,**health):
        p=self._provider(provider);self.store.audit(p,'RECOVERY_VERIFICATION_STARTED')
        s=self.record_snapshot(p,**health,source='RECOVERY_VERIFICATION');ok=all([s['credential_health']=='HEALTHY',s['provider_health']=='HEALTHY',s['identity_health']=='VALID',s['capability_health']=='AVAILABLE']) and self.snapshot_freshness(s,now=health.get('checked_at'))=='FRESH'
        ev='RECOVERY_VERIFICATION_PASSED' if ok else 'RECOVERY_VERIFICATION_FAILED';self.store.audit(p,ev,snapshot_id=s['snapshot_id'])
        return {'provider':p,'state':'READY_FOR_REACTIVATION' if ok else 'RECOVERY_FAILED','reactivated':False,'snapshot_id':s['snapshot_id']}
    def read_model(self,*,now=None,activation_states=None):
        act=activation_states or {};items=[]
        for p in SUPPORTED_PROVIDERS:
            s=self.latest_snapshot(p) or {};a=act.get(p,{})
            e=self.production_eligibility(p,global_state=a.get('global_state','UNKNOWN'),provider_state=a.get('provider_state','UNKNOWN'),now=now);items.append({'provider':p,'credential_health':s.get('credential_health','UNKNOWN'),'provider_health':s.get('provider_health','UNKNOWN'),'identity_health':s.get('identity_health','UNVERIFIED'),'capability_health':s.get('capability_health','UNKNOWN'),'freshness':e['freshness'],'eligibility':e['state'],'last_check':s.get('checked_at'),'expiry':s.get('valid_until'),'suspension_recommended':self.suspension_recommendation(p,now=now)['recommended']})
        summary={'providers_healthy':sum(1 for x in items if x['provider_health']=='HEALTHY'),'production_eligible':sum(1 for x in items if x['eligibility']=='ELIGIBLE'),'credentials_expiring_soon':sum(1 for x in items if x['credential_health']=='EXPIRING_SOON'),'suspension_recommended':sum(1 for x in items if x['suspension_recommended']),'stale_snapshots':sum(1 for x in items if x['freshness']=='STALE')}
        return {'version':PRODUCTION_HEALTH_VERSION,'providers':items,'summary':summary,'automatic_reactivation':False}

    def build_credential_operational_snapshot(
        self,
        *,
        provider,
        credential_ref,
        lifecycle,
        now=None,
        freshness_ttl_seconds=900,
    ):
        from datetime import datetime, timezone

        allowed_states = {
            "VALID",
            "EXPIRING",
            "EXPIRED",
            "UNKNOWN",
        }

        item = (
            dict(lifecycle)
            if isinstance(lifecycle, dict)
            else {}
        )

        state = str(
            item.get("health_state")
            or "UNKNOWN"
        ).strip().upper()

        if state not in allowed_states:
            state = "UNKNOWN"

        provider_norm = str(
            provider or ""
        ).strip().upper()

        credential_ref_norm = str(
            credential_ref or ""
        ).strip()

        checked_at = str(
            item.get("checked_at")
            or ""
        ).strip()

        expires_at = str(
            item.get("expires_at")
            or ""
        ).strip()

        rotation_status = str(
            item.get("rotation_status")
            or ""
        ).strip().upper()

        warning_required = bool(
            item.get("warning_required")
            or state == "EXPIRING"
        )

        def parse_iso(value):
            raw = str(value or "").strip()
            if not raw:
                return None

            if raw.endswith("Z"):
                raw = raw[:-1] + "+00:00"

            try:
                parsed = datetime.fromisoformat(raw)
            except ValueError:
                return None

            if parsed.tzinfo is None:
                return None

            return parsed.astimezone(
                timezone.utc
            )

        if now is None:
            now_dt = datetime.now(
                timezone.utc
            )
        elif isinstance(now, datetime):
            if now.tzinfo is None:
                now_dt = None
            else:
                now_dt = now.astimezone(
                    timezone.utc
                )
        else:
            now_dt = parse_iso(now)

        checked_dt = parse_iso(
            checked_at
        )
        expiry_dt = parse_iso(
            expires_at
        )

        ttl = int(
            freshness_ttl_seconds
        )

        if ttl < 0:
            raise ValueError(
                "CREDENTIAL_HEALTH_FRESHNESS_TTL_INVALID"
            )

        if (
            checked_dt is None
            or now_dt is None
        ):
            freshness = "UNKNOWN"
        else:
            age_seconds = (
                now_dt - checked_dt
            ).total_seconds()

            if age_seconds < 0:
                freshness = "UNKNOWN"
            elif age_seconds <= ttl:
                freshness = "FRESH"
            else:
                freshness = "STALE"

        if (
            expiry_dt is None
            or now_dt is None
        ):
            remaining_seconds = None
        else:
            remaining_seconds = (
                expiry_dt - now_dt
            ).total_seconds()

        policy = {
            "VALID": (
                "NONE",
                "",
            ),
            "EXPIRING": (
                "ROTATION_RECOMMENDED",
                "CREDENTIAL_EXPIRING",
            ),
            "EXPIRED": (
                "ROTATION_REQUIRED",
                "CREDENTIAL_EXPIRED",
            ),
            "UNKNOWN": (
                "INVESTIGATION_REQUIRED",
                "CREDENTIAL_HEALTH_UNKNOWN",
            ),
        }

        (
            action_required,
            safe_reason_code,
        ) = policy[state]

        return {
            "provider": provider_norm,
            "credential_ref": credential_ref_norm,
            "health_state": state,
            "warning_required": warning_required,
            "expires_at": expires_at,
            "remaining_seconds": remaining_seconds,
            "rotation_status": rotation_status,
            "checked_at": checked_at,
            "freshness": freshness,
            "action_required": action_required,
            "safe_reason_code": safe_reason_code,
        }

    def build_credential_expiry_alert(
        self,
        snapshot,
    ):
        item = (
            dict(snapshot)
            if isinstance(snapshot, dict)
            else {}
        )

        allowed_states = {
            "VALID",
            "EXPIRING",
            "EXPIRED",
            "UNKNOWN",
        }

        state = str(
            item.get("health_state")
            or "UNKNOWN"
        ).strip().upper()

        if state not in allowed_states:
            state = "UNKNOWN"

        freshness = str(
            item.get("freshness")
            or "UNKNOWN"
        ).strip().upper()

        if freshness not in {
            "FRESH",
            "STALE",
            "UNKNOWN",
        }:
            freshness = "UNKNOWN"

        provider = str(
            item.get("provider")
            or ""
        ).strip().upper()

        credential_ref = str(
            item.get("credential_ref")
            or ""
        ).strip()

        warning_required = bool(
            item.get("warning_required")
        )

        expires_at = str(
            item.get("expires_at")
            or ""
        ).strip()

        remaining_seconds = item.get(
            "remaining_seconds"
        )

        rotation_status = str(
            item.get("rotation_status")
            or ""
        ).strip().upper()

        checked_at = str(
            item.get("checked_at")
            or ""
        ).strip()

        if state == "EXPIRED":
            alert_state = "CRITICAL"
            severity = "CRITICAL"
            code = "CREDENTIAL_EXPIRED"
            action_required = "ROTATION_REQUIRED"
        elif state == "EXPIRING":
            alert_state = "WARNING"
            severity = "WARNING"
            code = "CREDENTIAL_EXPIRING"
            action_required = "ROTATION_RECOMMENDED"
        elif state == "UNKNOWN":
            alert_state = "WARNING"
            severity = "WARNING"
            code = "CREDENTIAL_HEALTH_UNKNOWN"
            action_required = "INVESTIGATION_REQUIRED"
        elif freshness in {"STALE", "UNKNOWN"}:
            alert_state = "WARNING"
            severity = "WARNING"
            code = "CREDENTIAL_HEALTH_STALE"
            action_required = "INVESTIGATION_REQUIRED"
        else:
            alert_state = "NONE"
            severity = "NONE"
            code = ""
            action_required = "NONE"

        acknowledgement_required = (
            alert_state
            in {
                "WARNING",
                "CRITICAL",
            }
        )

        return {
            "provider": provider,
            "credential_ref": credential_ref,
            "health_state": state,
            "freshness": freshness,
            "alert_state": alert_state,
            "severity": severity,
            "code": code,
            "action_required": action_required,
            "warning_required": warning_required,
            "acknowledgement_required": acknowledgement_required,
            "expires_at": expires_at,
            "remaining_seconds": remaining_seconds,
            "rotation_status": rotation_status,
            "checked_at": checked_at,
        }
