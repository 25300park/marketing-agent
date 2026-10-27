# -*- coding: utf-8 -*-
"""Reference-only runtime credential resolution."""
import re
from src.foundations.credential_contracts import parse_credential_ref, redact_credential_ref
from credential_security_service import CredentialSecurityService
from runtime_secret_provider import EnvSecretProvider

class CredentialResolver:
    def __init__(self, secret_provider=None, security_service=None):
        self.secret_provider = secret_provider or EnvSecretProvider()
        self.security = security_service or CredentialSecurityService()

    @staticmethod
    def _secret_name(parsed):
        safe = re.sub(r"[^A-Za-z0-9]+", "_", parsed["name"]).strip("_").upper()
        return f"MRHOMES_CRED_{parsed['channel']}_{safe}"

    def resolve(self, channel, credential_ref, credential_metadata):
        safe = self.security.validate(channel=channel, credential_ref=credential_ref, credential_metadata=credential_metadata)
        parsed = parse_credential_ref(credential_ref)
        try:
            secret = self.secret_provider.resolve(self._secret_name(parsed))
        except ValueError as exc:
            credential_type = str((credential_metadata or {}).get("credential_type", "")).upper()
            if (
                str(exc) == "RUNTIME_SECRET_NOT_FOUND"
                and parsed["channel"] == "WORDPRESS"
                and credential_type == "APP_PASSWORD_REF"
            ):
                secret = self.secret_provider.resolve("WORDPRESS_APPLICATION_PASSWORD")
            elif (
                str(exc) == "RUNTIME_SECRET_NOT_FOUND"
                and parsed["channel"] == "WORDPRESS"
                and credential_type == "OAUTH_ACCESS_TOKEN_REF"
            ):
                secret = self.secret_provider.resolve("PH22_WORDPRESS_ACCESS_TOKEN")
            else:
                raise
        return {"secret": secret, "safe_context": {**safe, "credential_ref_redacted": redact_credential_ref(credential_ref), "secret_resolved": True, "network_used": False}}

    def resolve_wordpress(self, *, credential_ref, credential_metadata):
        resolved = self.resolve("WORDPRESS", credential_ref, credential_metadata)
        username = self.secret_provider.resolve("WORDPRESS_USERNAME")
        return {
            "username": username,
            "application_password": resolved["secret"],
            "safe_context": dict(resolved["safe_context"]),
        }

    def resolve_wordpress_oauth(self, *, credential_ref, credential_metadata):
        resolved = self.resolve("WORDPRESS", credential_ref, credential_metadata)
        return {
            "access_token": resolved["secret"],
            "safe_context": dict(resolved["safe_context"]),
        }
