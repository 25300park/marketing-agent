from pathlib import Path
import tomllib

data = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
assert "psycopg[binary]>=3.2,<4" in set(data["project"]["dependencies"])
assert data["project"]["requires-python"] == "~=3.12.0"

print("VCL04B_POSTGRES_DEPENDENCY_DECLARED_PASS = True")
print("VCL04B_PYTHON_VERSION_PIN_PRESERVED_PASS = True")
