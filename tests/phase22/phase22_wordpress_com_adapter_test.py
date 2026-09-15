import unittest

try:
    from phase22_wordpress_com_adapter import WordPressComAdapter
except Exception:
    WordPressComAdapter = None


class RecordingTransport:
    def __init__(self):
        self.calls = []

    def request(self, method, url, headers, json_body):
        self.calls.append((method, url, headers, json_body))
        return {
            "status_code": 201,
            "json": {
                "id": 123,
                "link": "https://yearlychallengedotblog.wordpress.com/2026/08/31/phase-22-canary/"
            },
        }


class WordPressComAdapterContractTest(unittest.TestCase):
    def test_wordpress_com_prepare_uses_public_api_site_posts_endpoint(self):
        self.assertIsNotNone(
            WordPressComAdapter,
            "phase22_wordpress_com_adapter.WordPressComAdapter must exist",
        )
        adapter = WordPressComAdapter(
            transport=RecordingTransport(),
            config={
                "api_base": "https://public-api.wordpress.com",
                "site_id": "250426648",
            },
        )
        request = {
            "provider": "WORDPRESS",
            "channel": "WORDPRESS",
            "mode": "CANARY",
            "operation": "PUBLISH",
            "credential_ref": "credref:wordpress-site-001",
            "asset_id": "site-001",
            "content": {
                "title": "Phase 22 controlled real-delivery CANARY verification",
                "content": "Phase 22 controlled real-delivery CANARY verification.",
            },
        }

        prepared = adapter.prepare_delivery(request)

        self.assertEqual(prepared["method"], "POST")
        self.assertEqual(
            prepared["url"],
            "https://public-api.wordpress.com/wp/v2/sites/250426648/posts",
        )
        self.assertEqual(prepared["json_body"]["status"], "publish")
        self.assertEqual(prepared["execution_authority"], "NONE")

    def test_wordpress_com_execute_injects_bearer_only_at_transport_boundary(self):
        self.assertIsNotNone(
            WordPressComAdapter,
            "phase22_wordpress_com_adapter.WordPressComAdapter must exist",
        )
        transport = RecordingTransport()
        adapter = WordPressComAdapter(
            transport=transport,
            config={
                "api_base": "https://public-api.wordpress.com",
                "site_id": "250426648",
            },
        )
        prepared = {
            "method": "POST",
            "url": "https://public-api.wordpress.com/wp/v2/sites/250426648/posts",
            "json_body": {
                "title": "Phase 22 CANARY",
                "content": "Controlled verification.",
                "status": "publish",
            },
            "execution_authority": "NONE",
        }

        result = adapter.execute_delivery(prepared, "local-oauth-access-token")

        self.assertEqual(result["status"], "SUCCEEDED")
        self.assertEqual(result["external_delivery"], "CONFIRMED")
        self.assertEqual(result["execution_authority"], "NONE")
        self.assertTrue(result["provider_reference"])

        method, url, headers, body = transport.calls[0]
        self.assertEqual(method, "POST")
        self.assertEqual(
            headers.get("Authorization"),
            "Bearer local-oauth-access-token",
        )
        self.assertNotIn("local-oauth-access-token", repr(prepared))
        self.assertNotIn("local-oauth-access-token", repr(body))


if __name__ == "__main__":
    unittest.main(verbosity=2)
