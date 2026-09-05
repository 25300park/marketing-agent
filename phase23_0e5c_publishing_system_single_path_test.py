from pathlib import Path
import re

text = Path("workspace.html").read_text(encoding="utf-8", errors="replace")

header_match = re.search(r'<header\b[\s\S]*?</header>', text, re.I)
assert header_match, "PHASE23_0E5C: top header not found"
header = header_match.group(0)

def find_header_control(label):
    matches = []
    for m in re.finditer(r'<(button|a)\b[^>]*>[\s\S]*?</\1>', header, re.I):
        block = m.group(0)
        if re.search(rf'\b{re.escape(label)}\b', block, re.I):
            opening = re.match(r'<(button|a)\b([^>]*)>', block, re.I | re.S)
            attrs = opening.group(2) if opening else ""
            onclick = re.search(r'onclick\s*=\s*["\']([^"\']+)["\']', attrs, re.I)
            matches.append(onclick.group(1).strip() if onclick else None)
    return matches

publishing = find_header_control("Publishing")
system = find_header_control("System")

assert publishing == ["openPublishingDashboard()"], (
    "PHASE23_0E5C: Publishing top-nav path drifted; "
    f"handlers={publishing}"
)
assert system == ["openSystemDashboard()"], (
    "PHASE23_0E5C: System top-nav path drifted; "
    f"handlers={system}"
)

assert re.search(
    r'function\s+openPublishingDashboard\s*\([^)]*\)\s*\{[\s\S]*?publishing-dashboard-overlay',
    text,
    re.I,
), "PHASE23_0E5C: Publishing open handler target drifted"

assert re.search(
    r'function\s+closePublishingDashboard\s*\([^)]*\)\s*\{[\s\S]*?publishing-dashboard-overlay',
    text,
    re.I,
), "PHASE23_0E5C: Publishing close handler target drifted"

assert re.search(
    r'function\s+openSystemDashboard\s*\([^)]*\)\s*\{[\s\S]*?system-dashboard-overlay',
    text,
    re.I,
), "PHASE23_0E5C: System open handler target drifted"

assert re.search(
    r'function\s+closeSystemDashboard\s*\([^)]*\)\s*\{[\s\S]*?system-dashboard-overlay',
    text,
    re.I,
), "PHASE23_0E5C: System close handler target drifted"

assert "showPhase23OperationsWorkspace" not in header, (
    "PHASE23_0E5C: top navigation must not bind Publishing/System "
    "to Phase23 operations workspace"
)

print("PHASE23_0E5C_PUBLISHING_SYSTEM_SINGLE_PATH_TEST = PASS")
print("PUBLISHING_TOP_NAV_CONTROL_COUNT = 1")
print("PUBLISHING_CANONICAL_HANDLER = openPublishingDashboard()")
print("PUBLISHING_CANONICAL_TARGET = publishing-dashboard-overlay")
print("SYSTEM_TOP_NAV_CONTROL_COUNT = 1")
print("SYSTEM_CANONICAL_HANDLER = openSystemDashboard()")
print("SYSTEM_CANONICAL_TARGET = system-dashboard-overlay")
print("TOP_NAV_PHASE23_WORKSPACE_BINDING = False")
