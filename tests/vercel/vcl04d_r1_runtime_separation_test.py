from pathlib import Path
import ast
import hashlib
import re
import tomllib

import serverless_runtime


LOCAL_HASHES = {
    "production_supervisor.py": "c74150adf317438cf1d8f225738b096db8d0d4ec1572d5e5f379aa783dfe8419",
    "production_server.py": "b7219f1a5591a9a027ba4d3061797cd8e908bb04525f232d354300a3e01ae74e",
    "wsgi.py": "34417a984f385094e981642ff078ba63396bbcb804fef5a491dda220253e6dd8",
    "api.py": "07fd50a32a52d1f05ada4cda019e94d4bcc7fe1c8e005c677eb3322dd0184f46",
}


class FakeConfig:
    def __init__(self, is_postgres):
        self.is_postgres = is_postgres


def test_local_runtime_files_are_unchanged():
    for name, expected in LOCAL_HASHES.items():
        actual = hashlib.sha256(
            Path(name).read_bytes()
        ).hexdigest()
        assert actual == expected, name


def test_serverless_entrypoint_is_process_free():
    source = Path("serverless_app.py").read_text(
        encoding="utf-8",
    )
    tree = ast.parse(source)

    forbidden = (
        "startup_runtime",
        "production_supervisor",
        "production_server",
        "waitress",
        "subprocess",
        "threading",
        "signal.",
        "app.run(",
        "serve(",
    )

    lowered = source.lower()

    # Comments/docstrings may describe forbidden behavior, so inspect
    # executable imports/calls independently as well.
    imports = []
    calls = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(
                alias.name
                for alias in node.names
            )
        elif isinstance(node, ast.ImportFrom):
            imports.append(node.module or "")
        elif isinstance(node, ast.Call):
            calls.append(
                ast.get_source_segment(
                    source,
                    node.func,
                )
                or ""
            )

    executable = "\n".join(imports + calls).lower()

    for token in forbidden:
        assert token.lower() not in executable, token

    assert "from api import app" in source
    assert "application = app" in source
    assert (
        source.index("require_serverless_postgres()")
        < source.index("from api import app")
    )


def test_serverless_database_guard():
    original = (
        serverless_runtime.resolve_database_provider_config
    )

    try:
        serverless_runtime.resolve_database_provider_config = (
            lambda sqlite_path, environ=None: FakeConfig(True)
        )

        config = (
            serverless_runtime.require_serverless_postgres({})
        )
        assert config.is_postgres is True

        serverless_runtime.resolve_database_provider_config = (
            lambda sqlite_path, environ=None: FakeConfig(False)
        )

        try:
            serverless_runtime.require_serverless_postgres({})
        except RuntimeError as exc:
            assert (
                str(exc)
                == "VERCEL_SERVERLESS_REQUIRES_POSTGRESQL"
            )
        else:
            raise AssertionError(
                "SQLITE_SERVERLESS_FAIL_CLOSED_REQUIRED"
            )

    finally:
        serverless_runtime.resolve_database_provider_config = (
            original
        )


def test_pyproject_vercel_entrypoint():
    data = tomllib.loads(
        Path("pyproject.toml").read_text(
            encoding="utf-8",
        )
    )

    assert (
        data["tool"]["vercel"]["entrypoint"]
        == "serverless_app:app"
    )


def test_wsgi_remains_local_runtime_entrypoint():
    source = Path("wsgi.py").read_text(
        encoding="utf-8",
    )

    assert "startup_runtime" in source
    assert "application = app" in source

    serverless = Path("serverless_app.py").read_text(
        encoding="utf-8",
    )

    assert "from wsgi import" not in serverless
    assert "import wsgi" not in serverless


if __name__ == "__main__":
    test_local_runtime_files_are_unchanged()
    test_serverless_entrypoint_is_process_free()
    test_serverless_database_guard()
    test_pyproject_vercel_entrypoint()
    test_wsgi_remains_local_runtime_entrypoint()

    print("VCL04D_R1_LOCAL_RUNTIME_UNCHANGED_PASS = True")
    print("VCL04D_R1_SERVERLESS_ENTRYPOINT_PROCESS_FREE_PASS = True")
    print("VCL04D_R1_POSTGRES_FAIL_CLOSED_PASS = True")
    print("VCL04D_R1_PYPROJECT_ENTRYPOINT_PASS = True")
    print("VCL04D_R1_WSGI_LOCAL_ONLY_PASS = True")
    print("VCL04D_R1_RUNTIME_SEPARATION_TEST_PASS = True")
