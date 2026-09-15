from __future__ import annotations

import tempfile
from pathlib import Path

from test_path_resolver import resolve_test_path


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "tests" / "phase23").mkdir(parents=True)

        modern = root / "tests" / "phase23" / "phase23_task1_test.py"
        legacy = root / "phase22_task1_test.py"
        modern.write_text("# modern\n", encoding="utf-8")
        legacy.write_text("# legacy\n", encoding="utf-8")

        got = resolve_test_path("phase23_task1_test.py", root=root)
        check(got == modern.resolve(), f"modern path not preferred: {got}")

        got = resolve_test_path("phase22_task1_test.py", root=root)
        check(got == legacy.resolve(), f"legacy root fallback failed: {got}")

        duplicate_legacy = root / "phase23_task1_test.py"
        duplicate_legacy.write_text("# legacy duplicate\n", encoding="utf-8")
        got = resolve_test_path("phase23_task1_test.py", root=root)
        check(got == modern.resolve(), "modern path must win over root fallback")

        try:
            resolve_test_path("../escape_test.py", root=root)
        except ValueError:
            pass
        else:
            raise AssertionError("path traversal must be rejected")

        try:
            resolve_test_path("missing_test.py", root=root)
        except FileNotFoundError:
            pass
        else:
            raise AssertionError("missing test must raise FileNotFoundError")

    print("CLEANUP_D1_TEST_PATH_RESOLVER_TEST = PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
