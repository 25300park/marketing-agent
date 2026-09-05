from pathlib import Path
import re

text = Path("workspace.html").read_text(encoding="utf-8")

required_functions = [
    "showPhase23OperationsWorkspace",
    "showPhase23DefaultWorkspace",
]

missing = [
    name for name in required_functions
    if not re.search(rf"\bfunction\s+{re.escape(name)}\s*\(", text)
]

campaign_binding = (
    "showPhase23OperationsWorkspace" in text
    and re.search(r"Campaign", text, re.I) is not None
)

default_binding = (
    "showPhase23DefaultWorkspace" in text
    and (
        re.search(r"Workspace", text, re.I) is not None
        or re.search(r"Chat", text, re.I) is not None
    )
)

assert not missing and campaign_binding and default_binding, (
    "PHASE23_0E5_NAVIGATION_RED: formal Campaign/Default workspace navigation "
    "does not exist yet. "
    f"missing_functions={missing}; "
    f"campaign_binding={bool(campaign_binding)}; "
    f"default_binding={bool(default_binding)}"
)

print("PHASE23_0E5_NAVIGATION_TEST = PASS")
