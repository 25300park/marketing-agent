from __future__ import annotations

import re
from pathlib import Path

_PHASE_RE = re.compile(r"^phase(?P<phase>\d+)(?:_|$)", re.IGNORECASE)


def _validated_filename(filename: str) -> str:
    candidate = Path(filename)
    if candidate.name != filename or filename in {"", ".", ".."}:
        raise ValueError(f"test filename must be a basename only: {filename!r}")
    return filename


def _phase_dir(filename: str) -> str | None:
    match = re.match(r"^phase(\d+)", filename, re.IGNORECASE)
    if not match:
        return None
    phase = int(match.group(1))
    if phase < 1:
        return None
    return f"phase{phase:02d}"


def resolve_test_path(filename: str, *, root: Path | str | None = None) -> Path:
    """Resolve a test file without breaking the legacy root layout.

    Resolution order:
    1. tests/phaseXX/<filename> for phase-prefixed tests
    2. tests/shared/<filename> for non-phase shared tests
    3. repository-root/<filename> as the legacy compatibility fallback

    Only basename filenames are accepted so callers cannot escape the repository
    through relative path segments.
    """
    filename = _validated_filename(filename)
    repo_root = Path(root).resolve() if root is not None else Path(__file__).resolve().parents[1]

    phase_dir = _phase_dir(filename)
    if phase_dir is not None:
        modern = repo_root / "tests" / phase_dir / filename
    else:
        modern = repo_root / "tests" / "shared" / filename

    if modern.is_file():
        return modern.resolve()

    legacy = repo_root / filename
    if legacy.is_file():
        return legacy.resolve()

    raise FileNotFoundError(
        f"test file not found in canonical or legacy location: {filename}"
    )

def resolve_test_reference(filename: str, *, root: Path | str | None = None) -> str:
    """Return a repository-relative test reference for legacy and canonical layouts."""
    filename = _validated_filename(filename)
    repo_root = Path(root).resolve() if root is not None else Path(__file__).resolve().parents[1]

    phase_dir = _phase_dir(filename)
    if phase_dir is not None:
        modern = repo_root / "tests" / phase_dir / filename
    else:
        modern = repo_root / "tests" / "shared" / filename

    if modern.is_file():
        return str(modern.relative_to(repo_root))

    legacy = repo_root / filename
    if legacy.is_file():
        return filename

    return filename
