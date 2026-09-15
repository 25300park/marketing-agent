from __future__ import annotations

import tempfile
from pathlib import Path
from test_path_resolver import resolve_test_reference

def check(cond, msg):
    if not cond:
        raise AssertionError(msg)

def main():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        samples = {
            "phase1p3_cross_process_test.py": "phase01",
            "phase2a_test.py": "phase02",
            "phase3a_test.py": "phase03",
            "phase4a_test.py": "phase04",
        }
        for name, folder in samples.items():
            target = root / "tests" / folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# x\n", encoding="utf-8")
            got = resolve_test_reference(name, root=root)
            expected = str(Path("tests") / folder / name)
            check(Path(got) == Path(expected), f"{name}: {got!r} != {expected!r}")
    print("CLEANUP_D6A_LEGACY_RESOLVER_TEST = PASS")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
