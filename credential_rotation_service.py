
from __future__ import annotations

import getpass
import os
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional


ATOMIC_REPLACEMENT = True
ROLLBACK_ON_POST_VALIDATION_FAILURE = True


@dataclass(frozen=True)
class CredentialRotationResult:
    ok: bool
    channel: str
    credential_ref: str
    secret_key: str
    backup_path: str
    preflight_validated: bool
    post_rotation_validated: bool
    rollback_performed: bool
    error_code: str
    rotated_at: str

    def as_dict(self) -> dict:
        return {
            "ok": self.ok,
            "channel": self.channel,
            "credential_ref": self.credential_ref,
            "secret_key": self.secret_key,
            "backup_path": self.backup_path,
            "preflight_validated": self.preflight_validated,
            "post_rotation_validated": self.post_rotation_validated,
            "rollback_performed": self.rollback_performed,
            "error_code": self.error_code,
            "rotated_at": self.rotated_at,
        }


def prompt_secret_hidden(prompt: str = "Paste replacement credential: ") -> str:
    value = getpass.getpass(prompt).strip()
    if not value:
        raise ValueError("CREDENTIAL_ROTATION_SECRET_REQUIRED")
    return value


class CredentialRotationService:
    def __init__(
        self,
        *,
        env_path: str | Path,
        secret_key: str,
        channel: str,
        credential_ref: str,
        preflight_validator: Callable[[str], bool],
        post_rotation_validator: Callable[[str], bool],
        backup_dir: Optional[str | Path] = None,
    ):
        self.env_path = Path(env_path)
        self.secret_key = str(secret_key or "").strip()
        self.channel = str(channel or "").strip().upper()
        self.credential_ref = str(credential_ref or "").strip()
        self.preflight_validator = preflight_validator
        self.post_rotation_validator = post_rotation_validator
        self.backup_dir = (
            Path(backup_dir)
            if backup_dir is not None
            else self.env_path.parent
        )

        if not self.secret_key:
            raise ValueError("CREDENTIAL_ROTATION_SECRET_KEY_REQUIRED")
        if not self.channel:
            raise ValueError("CREDENTIAL_ROTATION_CHANNEL_REQUIRED")
        if not self.credential_ref:
            raise ValueError("CREDENTIAL_ROTATION_REF_REQUIRED")
        if not callable(self.preflight_validator):
            raise ValueError("CREDENTIAL_ROTATION_PREFLIGHT_REQUIRED")
        if not callable(self.post_rotation_validator):
            raise ValueError("CREDENTIAL_ROTATION_POST_VALIDATION_REQUIRED")

    @staticmethod
    def _utc_now() -> datetime:
        return datetime.now(timezone.utc)

    def _read_lines(self) -> list[str]:
        return self.env_path.read_text(
            encoding="utf-8",
            errors="strict",
        ).splitlines(keepends=True)

    def _replace_secret_atomic(self, new_secret: str) -> None:
        lines = self._read_lines()
        matches = 0
        output = []

        for raw in lines:
            newline = ""
            body = raw

            if raw.endswith("\r\n"):
                newline = "\r\n"
                body = raw[:-2]
            elif raw.endswith("\n"):
                newline = "\n"
                body = raw[:-1]

            if "=" in body:
                key, _ = body.split("=", 1)
                if key.strip() == self.secret_key:
                    matches += 1
                    output.append(
                        f"{key}={new_secret}{newline}"
                    )
                    continue

            output.append(raw)

        if matches != 1:
            raise ValueError(
                "CREDENTIAL_ROTATION_SECRET_KEY_MATCH_COUNT_INVALID"
            )

        fd, tmp_name = tempfile.mkstemp(
            prefix=".credential-rotation-",
            suffix=".tmp",
            dir=str(self.env_path.parent),
            text=True,
        )

        try:
            with os.fdopen(
                fd,
                "w",
                encoding="utf-8",
                newline="",
            ) as handle:
                handle.writelines(output)
                handle.flush()
                os.fsync(handle.fileno())

            os.replace(tmp_name, self.env_path)
        except Exception:
            try:
                os.unlink(tmp_name)
            except Exception:
                pass
            raise

    def _backup(self) -> Path:
        self.backup_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        stamp = self._utc_now().strftime(
            "%Y%m%d-%H%M%S"
        )

        backup = self.backup_dir / (
            f"{self.env_path.name}.credential-rotation-backup-{stamp}"
        )

        shutil.copy2(
            self.env_path,
            backup,
        )

        return backup

    def rotate(self, new_secret: str) -> CredentialRotationResult:
        secret = str(new_secret or "").strip()
        if not secret:
            raise ValueError(
                "CREDENTIAL_ROTATION_SECRET_REQUIRED"
            )

        if not self.env_path.exists():
            raise ValueError(
                "CREDENTIAL_ROTATION_ENV_NOT_FOUND"
            )

        preflight_ok = bool(
            self.preflight_validator(secret)
        )

        if not preflight_ok:
            return CredentialRotationResult(
                ok=False,
                channel=self.channel,
                credential_ref=self.credential_ref,
                secret_key=self.secret_key,
                backup_path="",
                preflight_validated=False,
                post_rotation_validated=False,
                rollback_performed=False,
                error_code="CREDENTIAL_ROTATION_PREFLIGHT_FAILED",
                rotated_at=self._utc_now().isoformat(),
            )

        backup = self._backup()
        rollback_performed = False

        try:
            self._replace_secret_atomic(
                secret
            )

            post_ok = bool(
                self.post_rotation_validator(secret)
            )

            if not post_ok:
                shutil.copy2(
                    backup,
                    self.env_path,
                )
                rollback_performed = True

                return CredentialRotationResult(
                    ok=False,
                    channel=self.channel,
                    credential_ref=self.credential_ref,
                    secret_key=self.secret_key,
                    backup_path=str(backup),
                    preflight_validated=True,
                    post_rotation_validated=False,
                    rollback_performed=True,
                    error_code="CREDENTIAL_ROTATION_POST_VALIDATION_FAILED",
                    rotated_at=self._utc_now().isoformat(),
                )

            return CredentialRotationResult(
                ok=True,
                channel=self.channel,
                credential_ref=self.credential_ref,
                secret_key=self.secret_key,
                backup_path=str(backup),
                preflight_validated=True,
                post_rotation_validated=True,
                rollback_performed=False,
                error_code="",
                rotated_at=self._utc_now().isoformat(),
            )

        except Exception:
            try:
                shutil.copy2(
                    backup,
                    self.env_path,
                )
                rollback_performed = True
            except Exception:
                pass

            return CredentialRotationResult(
                ok=False,
                channel=self.channel,
                credential_ref=self.credential_ref,
                secret_key=self.secret_key,
                backup_path=str(backup),
                preflight_validated=True,
                post_rotation_validated=False,
                rollback_performed=rollback_performed,
                error_code="CREDENTIAL_ROTATION_FAILED",
                rotated_at=self._utc_now().isoformat(),
            )
