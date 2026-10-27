# -*- coding: utf-8 -*-
"""WordPress.com OAuth/Bearer LIVE adapter.

This is a narrow provider-specific surface over the existing Phase 3-FINAL-B
WordPressRealAdapter. It preserves the current LIVE safety, CANARY Draft,
PRODUCTION same-post promotion, failure normalization, and receipt contracts,
while swapping only endpoint construction and credential/header handling for
WordPress.com.
"""
from __future__ import annotations

from urllib.parse import urlparse

from wordpress_real_adapter import WordPressRealAdapter


WORDPRESS_COM_API_BASE = "https://public-api.wordpress.com"
WORDPRESS_COM_HEALTH_URL = (
    "https://public-api.wordpress.com/rest/v1.1/me/posts?number=1"
)


class WordPressComRealAdapter(WordPressRealAdapter):
    adapter_id = "LIVE_WORDPRESS"

    def __init__(
        self,
        *,
        credential_resolver,
        transport,
        site_id,
        safety_service=None,
    ):
        super().__init__(
            credential_resolver=credential_resolver,
            transport=transport,
            base_url=WORDPRESS_COM_API_BASE,
            safety_service=safety_service,
        )
        self.site_id = str(site_id or "").strip()

    def capabilities(self):
        item = dict(super().capabilities())
        item["provider_mode"] = "WORDPRESS_COM"
        item["oauth_bearer"] = True
        return item

    def validate_configuration(self):
        parsed = urlparse(WORDPRESS_COM_API_BASE)
        if parsed.scheme.lower() != "https" or parsed.netloc != "public-api.wordpress.com":
            raise ValueError("WORDPRESS_COM_API_BASE_INVALID")
        if not self.site_id or not self.site_id.isdigit():
            raise ValueError("WORDPRESS_COM_SITE_ID_INVALID")
        return True

    def posts_url(self):
        self.validate_configuration()
        return f"{WORDPRESS_COM_API_BASE}/wp/v2/sites/{self.site_id}/posts"

    def health_url(self):
        self.validate_configuration()
        return WORDPRESS_COM_HEALTH_URL

    def post_url(self, post_id):
        value = str(post_id or "").strip()
        if not value:
            raise ValueError("WORDPRESS_POST_ID_REQUIRED")
        if not value.isdigit():
            raise ValueError("WORDPRESS_POST_ID_INVALID")
        return f"{self.posts_url()}/{value}"

    def _credentials(self, credential_ref, credential_metadata):
        return self.credential_resolver.resolve_wordpress_oauth(
            credential_ref=credential_ref,
            credential_metadata=credential_metadata,
        )

    @staticmethod
    def _headers(credentials):
        token = str(credentials.get("access_token") or "").strip()
        if not token:
            raise ValueError("CREDENTIAL_RESOLUTION_FAILED")
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/json",
        }
