# -*- coding: utf-8 -*-
"""Expiring credential health projection and local revalidation."""
from datetime import datetime, timezone, timedelta
import json
from src.foundations.publishing_contracts import sha256_json
from credential_security_service import CredentialSecurityService, assert_no_raw_secret

_ALLOWED = {"HEALTHY","DEGRADED","INVALID","STALE"}

class CredentialHealthService:
    def __init__(self, store, ttl_seconds=900, security_service=None):
        self.store=store; self.ttl_seconds=int(ttl_seconds); self.security=security_service or CredentialSecurityService()
    @staticmethod
    def _dt(value=None):
        if value is None: return datetime.now(timezone.utc)
        dt=datetime.fromisoformat(str(value).replace("Z","+00:00")) if not isinstance(value,datetime) else value
        return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
    def record_health(self, credential_ref, channel, status, *, checked_at=None, safe_metadata=None):
        status=str(status or "").upper()
        if status not in _ALLOWED: raise ValueError("CREDENTIAL_HEALTH_STATUS_INVALID")
        checked=self._dt(checked_at); expires=checked+timedelta(seconds=self.ttl_seconds)
        meta=dict(safe_metadata or {})
        assert_no_raw_secret(meta)
        evidence=sha256_json({"credential_ref":credential_ref,"channel":str(channel).upper(),"status":status,"checked_at":checked.isoformat(timespec="seconds"),"expires_at":expires.isoformat(timespec="seconds"),"safe_metadata":meta})
        with self.store._connect() as conn:
            conn.execute("""INSERT INTO marketing_credential_health(credential_ref,channel,status,checked_at,expires_at,safe_metadata_json,evidence_hash)
              VALUES(?,?,?,?,?,?,?) ON CONFLICT(credential_ref) DO UPDATE SET channel=excluded.channel,status=excluded.status,checked_at=excluded.checked_at,expires_at=excluded.expires_at,safe_metadata_json=excluded.safe_metadata_json,evidence_hash=excluded.evidence_hash""",
              (str(credential_ref),str(channel).upper(),status,checked.isoformat(timespec="seconds"),expires.isoformat(timespec="seconds"),json.dumps(meta,ensure_ascii=False,sort_keys=True),evidence))
            conn.commit()
        return self.get_health(credential_ref, now=checked)
    def get_health(self, credential_ref, *, now=None):
        with self.store._connect() as conn: row=conn.execute("SELECT * FROM marketing_credential_health WHERE credential_ref=? LIMIT 1",(str(credential_ref),)).fetchone()
        if row is None: return None
        item=dict(row); item["safe_metadata"]=json.loads(item.pop("safe_metadata_json","{}") or "{}")
        if self._dt(now) >= self._dt(item["expires_at"]): item["status"]="STALE"
        return item
    def require_healthy(self, credential_ref, *, now=None):
        item=self.get_health(credential_ref, now=now)
        if item is None: raise ValueError("CREDENTIAL_HEALTH_REQUIRED")
        if item["status"]=="STALE": raise ValueError("CREDENTIAL_HEALTH_STALE")
        if item["status"]!="HEALTHY": raise ValueError("CREDENTIAL_HEALTH_NOT_HEALTHY")
        return item
    def revalidate_local(self, channel, credential_ref, credential_metadata):
        return self.security.validate(channel=channel,credential_ref=credential_ref,credential_metadata=credential_metadata)
