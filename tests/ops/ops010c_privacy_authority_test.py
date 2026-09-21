from pathlib import Path

text = Path("workspace.html").read_text(
    encoding="utf-8",
    errors="ignore",
)

start = text.index("<!-- OPS-010 UNIFIED CONSOLE SCRIPT START -->")
end = text.index("<!-- OPS-010 UNIFIED CONSOLE SCRIPT END -->")
block = text[start:end].lower()

assert "comment_text" not in block
assert "author_ref" not in block

for forbidden in (
    "indexeddb",
    "localstorage.setitem",
    "sessionstorage.setitem",
    "document.cookie",
    "provider_reference",
    "credential",
    "secret",
    "api_key",
):
    assert forbidden not in block

assert "raw text hidden" in text.lower()
assert (
    "crm lead creation and attribution write remain non-executable"
    in text.lower()
)

print("OPS010C_RAW_COMMENT_NOT_RENDERED_PASS = True")
print("OPS010C_AUTHOR_REF_NOT_RENDERED_PASS = True")
print("OPS010C_DIRECT_SECRET_STORAGE_ABSENT_PASS = True")
print("OPS010C_LEAD_PROMOTION_NON_EXECUTABLE_LABEL_PASS = True")
print("OPS010C_PRIVACY_AUTHORITY_TEST = PASS")
