from pathlib import Path
import re

text = Path("workspace.html").read_text(encoding="utf-8")

m = re.search(
    r'<(?P<tag>[a-zA-Z0-9]+)\b(?P<attrs>[^>]*\bid=["\']phase23-operations-workspace["\'][^>]*)>',
    text,
    re.I | re.S,
)

assert m is not None, (
    "PHASE23_0E5_HIDDEN_RED: #phase23-operations-workspace is missing; "
    "the formal in-console Operations host has not been created."
)

attrs = m.group("attrs")
cm = re.search(r'\bclass=["\']([^"\']*)["\']', attrs, re.I | re.S)
classes = set((cm.group(1) if cm else "").split())

assert "hidden" in classes, (
    "PHASE23_0E5_HIDDEN_RED: #phase23-operations-workspace must be hidden by default "
    "so the existing 3-column Agent / Chat / Shared Memory console remains the default view."
)

print("PHASE23_0E5_OPERATIONS_WORKSPACE_HIDDEN_TEST = PASS")
