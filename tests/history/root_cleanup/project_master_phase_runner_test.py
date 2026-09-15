from pathlib import Path
import importlib.util
import tempfile

RUNNER = Path("tools/project_master_phase_runner.py")
assert RUNNER.exists(), "runner missing"

spec = importlib.util.spec_from_file_location("project_master_phase_runner", RUNNER)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

with tempfile.TemporaryDirectory() as td:
    root = Path(td)

    # Phase 8 is handled as a closed composite phase from its own report.
    reports = root / "reports"
    reports.mkdir()
    (reports / "phase8_master_runner_v2.json").write_text(
        '{"overall":"PASS","last_phase_found":"8-19"}',
        encoding="utf-8",
    )
    (reports / "phase8_tail_scan.json").write_text(
        '{"phase8_20":{"classification":"NO_EVIDENCE_FOUND"}}',
        encoding="utf-8",
    )

    # Top-level phases after 8.
    (root / "phase9_task1_test.py").write_text("print('PASS')", encoding="utf-8")
    (root / "phase9_verify.py").write_text("print('PASS')", encoding="utf-8")
    (root / "phase10_task1_test.py").write_text("print('PASS')", encoding="utf-8")
    (root / "phase10_verify.py").write_text("print('PASS')", encoding="utf-8")
    (root / "phase12_task1_test.py").write_text("print('PASS')", encoding="utf-8")

    assert m.phase8_closed(root) is True
    assert m.discover_top_level_phases(root) == [9, 10, 12]
    assert m.next_gap_after(8, [9, 10, 12]) == 11
    assert [p.name for p in m.discover_verify_files(root, 9)] == ["phase9_verify.py"]

print("PROJECT_MASTER_PHASE_RUNNER_TEST = PASS")
