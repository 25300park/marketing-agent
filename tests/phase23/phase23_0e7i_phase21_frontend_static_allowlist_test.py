from pathlib import Path

src = Path("phase21_verify.py").read_text(encoding="utf-8", errors="replace")

required = [
    "phase23_0e2_console_layout_regression_test.py",
    "phase23_0e3_document_structure_regression_test.py",
    "phase23_0e5b_campaign_single_path_test.py",
    "phase23_0e5c_publishing_system_single_path_test.py",
    "phase23_0e6_cleanup_red_test.py",
    "phase23_0e7e_readonly_contract_red_test.py",
]

for name in required:
    assert name in src, (
        "PHASE23_0E7I_RED: final frontend contract allowlist missing "
        f"required test {name}"
    )

assert "frontend_static_contract_tests" in src, (
    "PHASE23_0E7I_RED: explicit frontend_static_contract_tests allowlist missing"
)

# Historical/intermediate E5 workspace-host tests must not be in the final allowlist.
for stale in [
    "phase23_0e5_campaign_mount_red_test.py",
    "phase23_0e5_operations_workspace_red_test.py",
    "phase23_0e5_operations_workspace_hidden_test.py",
]:
    marker = f'"{stale}"'
    if marker in src:
        # It may still exist elsewhere in comments/history, but must not be located
        # inside the explicit final-contract allowlist block.
        start = src.find("frontend_static_contract_tests")
        end = src.find("for p in", start)
        block = src[start:end] if start >= 0 and end > start else ""
        assert marker not in block, (
            f"PHASE23_0E7I_RED: superseded E5 test present in final allowlist: {stale}"
        )

print("PHASE23_0E7I_ALLOWLIST_TEST = PASS")
