# -*- coding: utf-8 -*-
"""Expiring credential health projection and local revalidation."""
from datetime import datetime, timezone, timedelta
import json
from src.foundations.publishing_contracts import sha256_json
from credential_security_service import CredentialSecurityService, assert_no_raw_secret

_ALLOWED = {"HEALTHY","DEGRADED","INVALID","STALE"}


VALID = "VALID"
EXPIRING = "EXPIRING"
EXPIRED = "EXPIRED"
UNKNOWN = "UNKNOWN"

DEFAULT_WARNING_THRESHOLD_DAYS = 7
WARNING_ENV_NAME = "FACEBOOK_CREDENTIAL_EXPIRY_WARNING_DAYS"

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

    @staticmethod
    def _d21_warning_threshold_days(value=None):
        if value is None:
            raw = str(
                __import__("os").environ.get(
                    WARNING_ENV_NAME,
                    "",
                )
            ).strip()
            if raw:
                try:
                    value = int(raw)
                except ValueError as exc:
                    raise ValueError(
                        "CREDENTIAL_WARNING_THRESHOLD_INVALID"
                    ) from exc
            else:
                value = DEFAULT_WARNING_THRESHOLD_DAYS

        try:
            value = int(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "CREDENTIAL_WARNING_THRESHOLD_INVALID"
            ) from exc

        if value < 0:
            raise ValueError(
                "CREDENTIAL_WARNING_THRESHOLD_INVALID"
            )

        return value

    @staticmethod
    def _d21_parse_expiry(value):
        text = str(value or "").strip()

        if not text:
            return None

        if text.endswith("Z"):
            text = text[:-1] + "+00:00"

        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            return None

        if parsed.tzinfo is None:
            return None

        return parsed.astimezone(timezone.utc)

    def evaluate_lifecycle(
        self,
        *,
        channel,
        credential_ref,
        provider_identity_verified,
        target_binding_verified,
        secret_resolved,
        scope_status,
        expires_at,
        expiry_source,
        rotation_status,
        checked_at=None,
        warning_threshold_days=None,
    ):
        now = self._dt(checked_at)
        warning_days = self._d21_warning_threshold_days(
            warning_threshold_days
        )

        channel_norm = str(channel or "").strip().upper()
        credential_ref_norm = str(
            credential_ref or ""
        ).strip()
        scope_status_norm = str(
            scope_status or ""
        ).strip().upper()
        expiry_source_norm = str(
            expiry_source or ""
        ).strip().lower()
        rotation_status_norm = str(
            rotation_status or ""
        ).strip().upper()

        expiry = self._d21_parse_expiry(
            expires_at
        )

        evidence_complete = all(
            (
                channel_norm,
                credential_ref_norm,
                expiry_source_norm,
                rotation_status_norm,
            )
        )

        if not evidence_complete:
            state = UNKNOWN
        elif not (
            bool(provider_identity_verified)
            and bool(target_binding_verified)
            and bool(secret_resolved)
        ):
            state = UNKNOWN
        elif expiry is None:
            state = UNKNOWN
        elif now >= expiry:
            state = EXPIRED
        else:
            seconds_left = (
                expiry - now
            ).total_seconds()
            threshold_seconds = (
                warning_days * 86400
            )
            state = (
                EXPIRING
                if seconds_left <= threshold_seconds
                else VALID
            )

        warning_required = (
            state == EXPIRING
        )
        live_allowed = state in {
            VALID,
            EXPIRING,
        }

        if state == EXPIRED:
            block_code = "CREDENTIAL_EXPIRED"
        elif state == UNKNOWN:
            block_code = "CREDENTIAL_HEALTH_UNKNOWN"
        else:
            block_code = ""

        return {
            "channel": channel_norm,
            "credential_ref": credential_ref_norm,
            "health_state": state,
            "provider_identity_verified": bool(
                provider_identity_verified
            ),
            "target_binding_verified": bool(
                target_binding_verified
            ),
            "secret_resolved": bool(
                secret_resolved
            ),
            "scope_status": scope_status_norm,
            "expires_at": (
                expiry.isoformat()
                if expiry is not None
                else str(expires_at or "")
            ),
            "expiry_source": (
                expiry_source_norm or "unknown"
            ),
            "rotation_status": rotation_status_norm,
            "checked_at": now.isoformat(),
            "warning_threshold_days": warning_days,
            "warning_required": warning_required,
            "live_allowed": live_allowed,
            "block_code": block_code,
        }

    @staticmethod
    def require_live_allowed(result):
        item = dict(result or {})
        state = str(
            item.get("health_state")
            or ""
        ).strip().upper()

        if state == EXPIRED:
            raise ValueError(
                "CREDENTIAL_EXPIRED"
            )

        if state == UNKNOWN:
            raise ValueError(
                "CREDENTIAL_HEALTH_UNKNOWN"
            )

        if state not in {
            VALID,
            EXPIRING,
        }:
            raise ValueError(
                "CREDENTIAL_HEALTH_UNKNOWN"
            )

        return item
