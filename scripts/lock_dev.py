"""Render exact wheel hashes from a separately downloaded candidate wheelhouse."""

import hashlib
import re
import sys
from pathlib import Path


def normalize(name: str) -> str:
    """Normalize distribution names as used in wheel filenames."""
    return re.sub(r"[-_.]+", "-", name).lower()


def read_pins(path: Path) -> dict[str, str]:
    """Accept one explicit version per distribution and no resolver directives."""
    pins: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        name, sep, version = line.partition("==")
        key = normalize(name)
        if not sep or not re.fullmatch(r"[a-z0-9-]+", key) or key in pins:
            raise ValueError(f"Invalid or duplicate pin: {line}")
        if not re.fullmatch(r"[0-9][a-zA-Z0-9.]*", version):
            raise ValueError(f"Invalid version: {line}")
        pins[key] = version
    return pins


def render(pins: dict[str, str], wheelhouse: Path) -> list[str]:
    """Require exactly one matching binary distribution per pin."""
    entries: dict[str, str] = {}
    for wheel in sorted(wheelhouse.glob("*.whl")):
        name, version, *_ = wheel.name.split("-")
        key = normalize(name)
        if pins.get(key) != version or key in entries:
            raise ValueError(f"Unexpected or duplicate wheel: {wheel.name}")
        with wheel.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        entries[key] = f"{key}=={version} --hash=sha256:{digest}"
    if entries.keys() != pins.keys():
        raise ValueError(f"Missing distributions: {sorted(pins.keys() - entries.keys())}")
    return [entries[key] for key in sorted(entries)]


def main() -> None:
    """Write lock content to stdout; callers retain and verify it."""
    args = sys.argv[1:]
    if len(args) != 1:
        raise SystemExit("Usage: python scripts/lock_dev.py WHEELHOUSE")
    pins = read_pins(Path("requirements-dev.in"))
    print("# CPython 3.11, Linux x86_64; binary wheels only.")
    print("\n".join(render(pins, Path(args[0]))))


if __name__ == "__main__":
    main()
