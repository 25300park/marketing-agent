
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from credential_rotation_service import (
    CredentialRotationService,
    prompt_secret_hidden,
)


class CredentialRotationServiceTests(unittest.TestCase):
    def make_env(self, tmp: Path, secret="OLD_SECRET"):
        path = tmp / ".env"
        path.write_text(
            "OTHER_KEY=value\n"
            "MRHOMES_CRED_FACEBOOK_PAGE_PUBLISHER_PRIMARY="
            + secret
            + "\n",
            encoding="utf-8",
        )
        return path

    def make_service(
        self,
        env_path,
        *,
        preflight=lambda value: True,
        post=lambda value: True,
    ):
        return CredentialRotationService(
            env_path=env_path,
            secret_key=(
                "MRHOMES_CRED_FACEBOOK_PAGE_PUBLISHER_PRIMARY"
            ),
            channel="FACEBOOK",
            credential_ref=(
                "credential-ref://facebook/"
                "page-publisher-primary"
            ),
            preflight_validator=preflight,
            post_rotation_validator=post,
            backup_dir=env_path.parent / "backups",
        )

    def test_successful_rotation_replaces_only_target_secret(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            env_path = self.make_env(root)

            service = self.make_service(env_path)
            result = service.rotate("NEW_SECRET")

            self.assertTrue(result.ok)
            text = env_path.read_text(encoding="utf-8")
            self.assertIn("OTHER_KEY=value", text)
            self.assertIn(
                "MRHOMES_CRED_FACEBOOK_PAGE_PUBLISHER_PRIMARY=NEW_SECRET",
                text,
            )
            self.assertNotIn("OLD_SECRET", text)
            self.assertTrue(result.preflight_validated)
            self.assertTrue(result.post_rotation_validated)
            self.assertFalse(result.rollback_performed)

    def test_preflight_failure_does_not_modify_env(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            env_path = self.make_env(root)

            service = self.make_service(
                env_path,
                preflight=lambda value: False,
            )
            before = env_path.read_text(encoding="utf-8")

            result = service.rotate("NEW_SECRET")
            after = env_path.read_text(encoding="utf-8")

            self.assertFalse(result.ok)
            self.assertEqual(before, after)
            self.assertEqual(
                result.error_code,
                "CREDENTIAL_ROTATION_PREFLIGHT_FAILED",
            )
            self.assertFalse(result.rollback_performed)

    def test_post_validation_failure_rolls_back(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            env_path = self.make_env(root)

            service = self.make_service(
                env_path,
                post=lambda value: False,
            )

            result = service.rotate("NEW_SECRET")
            text = env_path.read_text(encoding="utf-8")

            self.assertFalse(result.ok)
            self.assertIn("OLD_SECRET", text)
            self.assertNotIn("NEW_SECRET", text)
            self.assertTrue(result.rollback_performed)
            self.assertEqual(
                result.error_code,
                "CREDENTIAL_ROTATION_POST_VALIDATION_FAILED",
            )

    def test_backup_is_created_before_rotation(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            env_path = self.make_env(root)

            service = self.make_service(env_path)
            result = service.rotate("NEW_SECRET")

            backup = Path(result.backup_path)
            self.assertTrue(backup.exists())
            self.assertIn(
                "OLD_SECRET",
                backup.read_text(encoding="utf-8"),
            )

    def test_duplicate_secret_key_fails_and_rolls_back(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            env_path = root / ".env"
            env_path.write_text(
                "MRHOMES_CRED_FACEBOOK_PAGE_PUBLISHER_PRIMARY=A\n"
                "MRHOMES_CRED_FACEBOOK_PAGE_PUBLISHER_PRIMARY=B\n",
                encoding="utf-8",
            )

            service = self.make_service(env_path)
            before = env_path.read_text(encoding="utf-8")

            result = service.rotate("NEW_SECRET")
            after = env_path.read_text(encoding="utf-8")

            self.assertFalse(result.ok)
            self.assertEqual(before, after)
            self.assertEqual(
                result.error_code,
                "CREDENTIAL_ROTATION_FAILED",
            )

    def test_result_never_contains_raw_secret(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            env_path = self.make_env(root)

            service = self.make_service(env_path)
            result = service.rotate("NEW_SECRET")
            payload = result.as_dict()

            self.assertNotIn("secret", payload)
            self.assertNotIn("access_token", payload)
            self.assertNotIn("refresh_token", payload)
            self.assertNotIn("NEW_SECRET", str(payload))

    def test_empty_secret_is_rejected_before_write(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            env_path = self.make_env(root)

            service = self.make_service(env_path)

            with self.assertRaisesRegex(
                ValueError,
                "CREDENTIAL_ROTATION_SECRET_REQUIRED",
            ):
                service.rotate("")

    def test_hidden_prompt_helper_rejects_empty_input(self):
        import credential_rotation_service as module

        old = module.getpass.getpass

        try:
            module.getpass.getpass = lambda prompt: ""
            with self.assertRaisesRegex(
                ValueError,
                "CREDENTIAL_ROTATION_SECRET_REQUIRED",
            ):
                prompt_secret_hidden()
        finally:
            module.getpass.getpass = old


if __name__ == "__main__":
    unittest.main()
