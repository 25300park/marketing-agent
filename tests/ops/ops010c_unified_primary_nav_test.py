from pathlib import Path
import re

text = Path("workspace.html").read_text(
    encoding="utf-8",
    errors="ignore",
)

assert text.count('id="ops010-primary-nav"') == 1

areas = re.findall(
    r'data-ops010-area="([A-Z_]+)"',
    text,
)

assert areas == [
    "OVERVIEW",
    "CAMPAIGNS",
    "APPROVALS",
    "PUBLISHING",
    "PERFORMANCE",
    "COMMENTS",
    "LEAD_CANDIDATES",
    "SYSTEM",
]

assert len(set(areas)) == 8

assert (
    'data-ops010-contract="OPS010_UNIFIED_CONSOLE_UX_CONTRACT_V1"'
    in text
)

print("OPS010C_PRIMARY_NAV_COUNT_PASS = True")
print("OPS010C_PRIMARY_NAV_ORDER_PASS = True")
print("OPS010C_PRIMARY_NAV_UNIQUE_PASS = True")
print("OPS010C_PRIMARY_NAV_TEST = PASS")
