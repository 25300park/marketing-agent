import io
import json
import unittest
import urllib.error

from phase22_provider_base import normalize_transport_error


class TransportErrorDetailTests(unittest.TestCase):
    def test_http_error_preserves_provider_json_detail(self):
        payload = {
            "error": {
                "message": "Fake Meta validation error",
                "type": "OAuthException",
                "code": 100,
                "error_subcode": 2207009,
            }
        }
        exc = urllib.error.HTTPError(
            url="https://graph.facebook.com/v25.0/fake/media",
            code=400,
            msg="Bad Request",
            hdrs={},
            fp=io.BytesIO(json.dumps(payload).encode("utf-8")),
        )

        normalized = normalize_transport_error(exc)

        self.assertEqual(normalized["status_code"], 400)
        self.assertEqual(normalized["detail"]["error"]["code"], 100)
        self.assertEqual(normalized["detail"]["error"]["error_subcode"], 2207009)
        self.assertEqual(
            normalized["detail"]["error"]["message"],
            "Fake Meta validation error",
        )

    def test_normalized_response_detail_survives_second_normalization(self):
        first = {
            "error_code": "UNKNOWN_PROVIDER_ERROR",
            "retryable": False,
            "status_code": 400,
            "detail": {
                "error": {
                    "message": "Fake provider error",
                    "code": 100,
                }
            },
        }

        normalized = normalize_transport_error(first)

        self.assertEqual(normalized["status_code"], 400)
        self.assertEqual(normalized["detail"]["error"]["code"], 100)
        self.assertEqual(
            normalized["detail"]["error"]["message"],
            "Fake provider error",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
