from pathlib import Path
import tomllib

path = Path("pyproject.toml")

assert path.exists()

data = tomllib.loads(
    path.read_text(
        encoding="utf-8"
    )
)

project = data["project"]

assert (
    project["requires-python"]
    == "~=3.12.0"
)

dependencies = set(
    project["dependencies"]
)

for prefix in (
    "Flask==",
    "requests==",
    "python-dotenv==",
    "google-genai==",
    "google-generativeai==",
    "google-api-python-client==",
):
    assert any(
        item.startswith(prefix)
        for item in dependencies
    ), prefix

local = set(
    project[
        "optional-dependencies"
    ][
        "local-production"
    ]
)

assert any(
    item.startswith(
        "waitress=="
    )
    for item in local
)

hosting = data[
    "tool"
][
    "mrhomes-hosting"
]

assert hosting[
    "database-local"
] == "sqlite"

assert hosting[
    "database-vercel-target"
] == "postgres"

print(
    "VCL04A_PYTHON_312_PIN_PASS = True"
)
print(
    "VCL04A_RUNTIME_DEPENDENCIES_PASS = True"
)
print(
    "VCL04A_LOCAL_WAITRESS_OPTIONAL_PASS = True"
)
print(
    "VCL04A_PYPROJECT_MANIFEST_TEST = PASS"
)
