# -*- coding: utf-8 -*-
"""Bounded fail-closed LIVE HTTP transport seam.

Phase 3-FINAL-A intentionally provides no real network sender. Provider
real adapters introduced later must inject an approved sender here.
"""
from urllib.parse import urlparse

class LiveHttpTransport:
    def __init__(self, sender=None, *, connect_timeout=5, read_timeout=15, max_response_bytes=1048576):
        self.sender=sender; self.connect_timeout=float(connect_timeout); self.read_timeout=float(read_timeout); self.max_response_bytes=int(max_response_bytes)
        if self.connect_timeout <= 0 or self.read_timeout <= 0 or self.max_response_bytes < 1: raise ValueError("LIVE_TRANSPORT_POLICY_INVALID")
    def request(self, method, url, *, headers=None, body=None):
        parsed=urlparse(str(url or ""))
        if parsed.scheme.lower()!="https": raise ValueError("LIVE_TRANSPORT_HTTPS_REQUIRED")
        if self.sender is None: raise ValueError("LIVE_TRANSPORT_SENDER_REQUIRED")
        try:
            result=self.sender(method=str(method or "GET").upper(),url=str(url),headers=dict(headers or {}),body=body,verify_tls=True,allow_redirects=False,connect_timeout=self.connect_timeout,read_timeout=self.read_timeout,retry_count=0,max_response_bytes=self.max_response_bytes)
        except TimeoutError as exc:
            raise ValueError("AMBIGUOUS_NETWORK") from exc
        except ConnectionError as exc:
            raise ValueError("AMBIGUOUS_NETWORK") from exc
        if not isinstance(result,dict): raise ValueError("LIVE_TRANSPORT_RESULT_INVALID")
        raw=result.get("body",b"")
        size=len(raw.encode("utf-8") if isinstance(raw,str) else (raw or b""))
        if size>self.max_response_bytes: raise ValueError("LIVE_TRANSPORT_RESPONSE_TOO_LARGE")
        status=int(result.get("status_code",0) or 0)
        if status in {401,403}: failure="AUTH_FAILURE"
        elif status==429: failure="RATE_LIMITED"
        elif status>=400: failure="PROVIDER_REJECTED"
        else: failure=""
        return {"status_code":status,"failure_class":failure,"body":raw,"headers":dict(result.get("headers") or {})}
