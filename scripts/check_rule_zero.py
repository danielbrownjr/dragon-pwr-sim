"""Reject forbidden punctuation in tracked project text."""

import subprocess
import sys
from pathlib import Path

TEXT_SUFFIXES = {
    ".py", ".md", ".txt", ".toml", ".ini", ".json", ".sh", ".yaml", ".yml", ".in", ".lock",
}
TEXT_NAMES = {"LICENSE", "NOTICE", ".gitignore", ".gitattributes", "Makefile", "R1-SHA256SUMS"}
FORBIDDEN = {chr(0x2013), chr(0x2014)}


def tracked_paths() -> list[Path]:
    """Read the index paths without splitting on whitespace."""
    result = subprocess.run(["git", "ls-files", "--cached", "-z"], check=True, capture_output=True)
    return [Path(name) for name in result.stdout.decode("utf-8").split("\0") if name]


def inspect(path: Path) -> list[str]:
    """Fail closed on missing, unreadable, or symlinked tracked text."""
    if path.suffix not in TEXT_SUFFIXES and path.name not in TEXT_NAMES:
        return []
    if path.is_symlink() or not path.is_file():
        return [f"{path}: expected a regular text file"]
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as error:
        return [f"{path}: {error}"]
    return [
        f"{path}:{number}: forbidden punctuation"
        for number, line in enumerate(lines, 1)
        if FORBIDDEN.intersection(line)
    ]


def main() -> int:
    """Check the working tree versions of all tracked text paths."""
    failures = [failure for path in tracked_paths() for failure in inspect(path)]
    for failure in failures:
        print(failure, file=sys.stderr)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
