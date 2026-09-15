from pathlib import Path
import importlib.util
import tempfile

RUNNER = Path("tools/phase8_master_runner.py")
assert RUNNER.exists(), "runner missing"

spec = importlib.util.spec_from_file_location("phase8_master_runner", RUNNER)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

with tempfile.TemporaryDirectory() as td:
    root = Path(td)

    # Phase 8-1 / 8-2 use irregular historical task filenames.
    (root / "phase8_1_task2_store_test.py").write_text("print('PASS')", encoding="utf-8")
    (root / "phase8_1_task3_service_test.py").write_text("print('PASS')", encoding="utf-8")
    (root / "phase8_1_task14_final_gate_test.py").write_text("print('PASS')", encoding="utf-8")
    (root / "phase8_2_task16_determinism_test.py").write_text("print('PASS')", encoding="utf-8")

    # Later phases use the regular 1..19 pattern.
    for n in (3, 4, 19):
        for task in range(1, 20):
            (root / f"phase8_{n}_task{task}_test.py").write_text("print('PASS')", encoding="utf-8")
        (root / f"phase8_{n}_verify.py").write_text("print('PASS')", encoding="utf-8")

    assert m.discover_phase_numbers(root) == [1, 2, 3, 4, 19]
    assert [p.name for p in m.discover_task_files(root, 1)] == [
        "phase8_1_task2_store_test.py",
        "phase8_1_task3_service_test.py",
        "phase8_1_task14_final_gate_test.py",
    ]
    assert m.discover_task_numbers(root, 1) == [2, 3, 14]
    assert m.expected_task_numbers(root, 1) == [2, 3, 14]
    assert m.expected_task_numbers(root, 2) == [16]
    assert m.expected_task_numbers(root, 3) == list(range(1, 20))
    assert m.phase_label(19) == "8-19"

print("PHASE8_MASTER_RUNNER_V2_TEST = PASS")
