"""
Phase 1-Q-5
Database Backup / Migration Safety
"""

import json
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from memory_store import DB_PATH


BASE_DIR = Path(__file__).resolve().parent

BACKUP_DIR = (
    BASE_DIR
    / "backups"
    / "database"
)

BACKUP_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


def _utc_now():
    return datetime.now(
        timezone.utc
    )


def _timestamp():
    return _utc_now().strftime(
        "%Y%m%dT%H%M%SZ"
    )


def sqlite_integrity_check(
    db_path,
):
    db_path = Path(
        db_path
    )

    if not db_path.exists():
        return {
            "ok": False,
            "error":
                "DATABASE_NOT_FOUND",
            "path":
                str(db_path),
        }

    try:
        conn = sqlite3.connect(
            str(db_path),
            timeout=30,
        )

        try:
            row = conn.execute(
                "PRAGMA integrity_check"
            ).fetchone()

        finally:
            conn.close()

        result = (
            str(
                row[0]
            ).strip()
            if row
            else ""
        )

        return {
            "ok":
                result.lower()
                == "ok",

            "result":
                result,

            "path":
                str(db_path),
        }

    except Exception as exc:
        return {
            "ok": False,
            "error": str(exc),
            "path": str(db_path),
        }


def create_database_backup(
    label="manual",
):
    source = Path(
        DB_PATH
    )

    if not source.exists():
        raise RuntimeError(
            "DATABASE_NOT_FOUND:"
            + str(source)
        )

    safe_label = "".join(
        c
        if (
            c.isalnum()
            or c in {
                "-",
                "_",
            }
        )
        else "_"
        for c in str(label)
    ).strip("_")

    if not safe_label:
        safe_label = "manual"

    backup_name = (
        "marketing_agent_memory_"
        + _timestamp()
        + "_"
        + safe_label
        + ".db"
    )

    backup_path = (
        BACKUP_DIR
        / backup_name
    )

    source_conn = (
        sqlite3.connect(
            str(source),
            timeout=30,
        )
    )

    destination_conn = (
        sqlite3.connect(
            str(backup_path),
            timeout=30,
        )
    )

    try:
        source_conn.backup(
            destination_conn
        )

    finally:
        destination_conn.close()
        source_conn.close()

    integrity = (
        sqlite_integrity_check(
            backup_path
        )
    )

    if not integrity.get(
        "ok"
    ):
        try:
            backup_path.unlink(
                missing_ok=True
            )
        except Exception:
            pass

        raise RuntimeError(
            "BACKUP_INTEGRITY_FAILED:"
            + str(
                integrity
            )
        )

    metadata = {
        "backup_file":
            str(
                backup_path
            ),

        "source_file":
            str(
                source
            ),

        "created_at":
            _utc_now().isoformat(),

        "label":
            safe_label,

        "size_bytes":
            backup_path.stat().st_size,

        "integrity":
            integrity.get(
                "result"
            ),
    }

    metadata_path = (
        backup_path.with_suffix(
            ".json"
        )
    )

    metadata_path.write_text(
        json.dumps(
            metadata,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return {
        "ok": True,
        **metadata,
        "metadata_file":
            str(
                metadata_path
            ),
    }


def list_database_backups():
    rows = []

    for path in sorted(
        BACKUP_DIR.glob(
            "marketing_agent_memory_*.db"
        ),
        reverse=True,
    ):
        rows.append(
            {
                "path": str(path),
                "name": path.name,
                "size_bytes":
                    path.stat().st_size,
            }
        )

    return rows


def create_migration_checkpoint(
    migration_id,
):
    migration_id = str(
        migration_id or ""
    ).strip()

    if not migration_id:
        raise ValueError(
            "MIGRATION_ID_REQUIRED"
        )

    integrity = (
        sqlite_integrity_check(
            DB_PATH
        )
    )

    if not integrity.get(
        "ok"
    ):
        raise RuntimeError(
            "SOURCE_DATABASE_INTEGRITY_FAILED:"
            + str(
                integrity
            )
        )

    backup = (
        create_database_backup(
            label=(
                "migration_"
                + migration_id
            )
        )
    )

    return {
        "ok": True,
        "migration_id":
            migration_id,
        "pre_migration_backup":
            backup,
    }


def validate_migration_result():
    return sqlite_integrity_check(
        DB_PATH
    )


def restore_database_backup(
    backup_path,
):
    backup_path = Path(
        backup_path
    )

    source = Path(
        DB_PATH
    )

    if not backup_path.exists():
        raise RuntimeError(
            "BACKUP_NOT_FOUND:"
            + str(
                backup_path
            )
        )

    backup_integrity = (
        sqlite_integrity_check(
            backup_path
        )
    )

    if not backup_integrity.get(
        "ok"
    ):
        raise RuntimeError(
            "RESTORE_SOURCE_INTEGRITY_FAILED:"
            + str(
                backup_integrity
            )
        )

    emergency_copy = (
        BACKUP_DIR
        / (
            "pre_restore_"
            + _timestamp()
            + ".db"
        )
    )

    if source.exists():
        shutil.copy2(
            source,
            emergency_copy,
        )

    shutil.copy2(
        backup_path,
        source,
    )

    restored_integrity = (
        sqlite_integrity_check(
            source
        )
    )

    if not restored_integrity.get(
        "ok"
    ):
        if emergency_copy.exists():
            shutil.copy2(
                emergency_copy,
                source,
            )

        raise RuntimeError(
            "RESTORE_VALIDATION_FAILED:"
            + str(
                restored_integrity
            )
        )

    return {
        "ok": True,
        "restored_from":
            str(
                backup_path
            ),
        "database":
            str(
                source
            ),
        "emergency_copy":
            (
                str(
                    emergency_copy
                )
                if emergency_copy.exists()
                else None
            ),
    }
