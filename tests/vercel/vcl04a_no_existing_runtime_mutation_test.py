from pathlib import Path

for path in (
    "api.py",
    "wsgi.py",
    "production_server.py",
    "production_supervisor.py",
):
    text = Path(path).read_text(
        encoding="utf-8",
        errors="ignore",
    )

    assert (
        "VCL04A_HOSTING_FOUNDATION_PATCH"
        not in text
    )

print(
    "VCL04A_NO_API_PATCH_PASS = True"
)
print(
    "VCL04A_NO_WSGI_PATCH_PASS = True"
)
print(
    "VCL04A_NO_LOCAL_PRODUCTION_PATCH_PASS = True"
)
print(
    "VCL04A_NO_EXISTING_RUNTIME_MUTATION_TEST = PASS"
)
