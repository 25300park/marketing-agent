from pathlib import Path

text = Path("workspace.html").read_text(encoding="utf-8", errors="replace")

required = [
    'id="phase23-executive-summary"',
    'data-phase23-role="executive-summary"',
    'Active Campaigns',
    'Needs Attention',
    'Awaiting QA',
    'Awaiting CEO',
    'Publishing Queue',
    'System Health',
]

missing = [token for token in required if token not in text]
assert not missing, (
    "PHASE23_0E8C1_RED: Main Console Executive Summary is missing. "
    f"missing={missing}"
)

# Summary is informational only. It must not introduce execution authority.
start = text.find('id="phase23-executive-summary"')
end = text.find("</section>", start)
block = text[start:end] if start >= 0 and end > start else ""

for forbidden in [
    "publish now",
    "go live",
    "approve production",
    "execute",
    "auto publish",
]:
    assert forbidden not in block.lower(), (
        f"PHASE23_0E8C1_RED: executive summary must remain read-only: {forbidden}"
    )

print("PHASE23_0E8C1_EXECUTIVE_SUMMARY_TEST = PASS")
