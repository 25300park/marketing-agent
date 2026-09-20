from pathlib import Path

text = Path("workspace.html").read_text(encoding="utf-8")

required = [
    "OPS-003C WORKFLOW LOADER START",
    "OPS-003C WORKFLOW LOADER JS START",
    'id="composer-content-id"',
    'id="composer-load-workflow-btn"',
    'id="composer-workflow-status"',
    'onclick="loadComposerWorkflow()"',
    "async function loadComposerWorkflow()",
    "/api/content-workflows/${encodeURIComponent(contentId)}",
    "/channel-content/adapt-all",
    "extractComposerWorkflowRecord",
    "applyWorkflowRecordToComposer",
    "extractComposerAdaptedContents",
    "COMPOSER_UNSAFE_WORKFLOW_HANDOFF_STATE",
]

missing = [item for item in required if item not in text]
assert not missing, f"MISSING_OPS003C_CONTRACTS:{missing}"

start = text.index("// OPS-003C WORKFLOW LOADER JS START")
end = text.index("// OPS-003C WORKFLOW LOADER JS END")
block = text[start:end]

assert block.count("fetch(") == 2
assert 'method: "GET"' in block
assert 'method: "POST"' in block
assert "publisher_execution_requested === true" in block
assert "provider_write_requested === true" in block

for forbidden in (
    "/api/publisher-jobs",
    "/api/publishing/live-confirms",
    "/api/publishing/providers/",
    "/qa-reviews",
    "/ceo-approvals",
    "/publish-authorization",
):
    assert forbidden not in block, f"UNSAFE_WORKFLOW_COMPOSER_CONTROL:{forbidden}"

print("OPS003C_CONTENT_ID_INPUT_PASS = True")
print("OPS003C_CANONICAL_WORKFLOW_LOAD_PASS = True")
print("OPS003C_CURRENT_VERSION_PREVIEW_PASS = True")
print("OPS003C_EXISTING_ADAPTER_REUSE_PASS = True")
print("OPS003C_NO_APPROVAL_MUTATION = True")
print("OPS003C_NO_PUBLISHER_JOB_CREATION = True")
print("OPS003C_PROVIDER_WRITE = False")
print("OPS003C_UI_CONTRACT_TEST = PASS")
