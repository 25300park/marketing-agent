from __future__ import annotations

import tempfile
from pathlib import Path

from test_path_resolver import resolve_test_reference


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "tests" / "phase23").mkdir(parents=True)

        legacy_name = "phase22_task1_test.py"
        modern_name = "phase23_task1_test.py"
        missing_name = "phase24_task1_test.py"

        (root / legacy_name).write_text("# legacy\n", encoding="utf-8")
        modern = root / "tests" / "phase23" / modern_name
        modern.write_text("# modern\n", encoding="utf-8")

        got = resolve_test_reference(legacy_name, root=root)
        check(got == legacy_name, f"legacy reference changed unexpectedly: {got!r}")

        got = resolve_test_reference(modern_name, root=root)
        expected = str(Path("tests") / "phase23" / modern_name)
        check(got == expected, f"modern relative reference incorrect: {got!r}")

        got = resolve_test_reference(missing_name, root=root)
        check(got == missing_name, f"missing reference must preserve legacy basename: {got!r}")

        try:
            resolve_test_reference("../escape_test.py", root=root)
        except ValueError:
            pass
        else:
            raise AssertionError("path traversal must be rejected")

    print("CLEANUP_D2_REFERENCE_RESOLVER_TEST = PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
