# -*- coding: utf-8 -*-
"""Reference-only runtime credential resolution."""
import re
from credential_contracts import parse_credential_ref, redact_credential_ref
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
        secret = self.secret_provider.resolve(self._secret_name(parsed))
        return {"secret": secret, "safe_context": {**safe, "credential_ref_redacted": redact_credential_ref(credential_ref), "secret_resolved": True, "network_used": False}}
