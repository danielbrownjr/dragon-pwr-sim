"""Build and inspect the local distributions, then exercise an installed wheel."""

import email
import hashlib
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.1.0.dev0"
NAME = "dragonpwr_sim"
STEM = f"{NAME}-{VERSION}"
PACKAGE_FILES = {
    f"{NAME}/{filename}"
    for filename in ("__init__.py", "__main__.py", "device.py", "fixtures.py", "server.py")
}
DIST_INFO = f"{STEM}.dist-info"
EGG_INFO = f"{NAME}.egg-info"
SOURCE_FILES = PACKAGE_FILES | {"LICENSE", "README.md", "pyproject.toml", "MANIFEST.in"}


def require(condition: bool, message: str) -> None:
    """Keep checks active even if Python optimization is enabled."""
    if not condition:
        raise RuntimeError(message)


def check_metadata(raw: bytes) -> None:
    """Verify dependency-free Python package metadata."""
    metadata = email.message_from_bytes(raw)
    require(metadata["Name"] == "dragonpwr-sim", "Unexpected package name")
    require(metadata["Version"] == VERSION, "Unexpected version")
    require(metadata["Requires-Python"] == ">=3.11", "Unexpected Python requirement")
    require(metadata["License-Expression"] == "MIT", "Unexpected license")
    require(not metadata.get_all("Requires-Dist"), "Unexpected runtime dependencies")


def inspect_wheel(wheel: Path) -> None:
    """Reject unexpected members and compare runtime source and license bytes."""
    expected = PACKAGE_FILES | {
        f"{DIST_INFO}/{name}"
        for name in ("METADATA", "WHEEL", "RECORD", "top_level.txt", "licenses/LICENSE")
    }
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "Duplicate wheel members")
        require(set(names) == expected,
                f"Unexpected wheel members: {sorted(set(names) ^ expected)}")
        require(archive.testzip() is None, "Wheel CRC failure")
        check_metadata(archive.read(f"{DIST_INFO}/METADATA"))
        for name in PACKAGE_FILES:
            require(archive.read(name) == (ROOT / name).read_bytes(), f"Changed wheel file: {name}")
        require(archive.read(f"{DIST_INFO}/licenses/LICENSE") == (ROOT / "LICENSE").read_bytes(),
                "Wheel license mismatch")
        print(f"Wheel members: {sorted(names)}", flush=True)


def source_members(archive: tarfile.TarFile) -> dict[str, tarfile.TarInfo]:
    """Accept regular files and known directories only."""
    directories = {STEM, f"{STEM}/{NAME}", f"{STEM}/{EGG_INFO}"}
    files: dict[str, tarfile.TarInfo] = {}
    for member in archive.getmembers():
        if member.isdir():
            require(member.name in directories, f"Unexpected directory: {member.name}")
        else:
            require(member.isfile(), f"Nonregular sdist member: {member.name}")
            require(member.name.startswith(f"{STEM}/"), f"Unexpected path: {member.name}")
            name = member.name.removeprefix(f"{STEM}/")
            require(name not in files, f"Duplicate sdist member: {name}")
            files[name] = member
    return files


def read_member(archive: tarfile.TarFile, member: tarfile.TarInfo) -> bytes:
    """Read an inspected member without extracting the archive."""
    stream = archive.extractfile(member)
    if stream is None:
        raise RuntimeError(f"Unreadable member: {member.name}")
    with stream:
        return stream.read()


def inspect_sdist(sdist: Path) -> None:
    """Require a minimal source distribution and unchanged source content."""
    expected = SOURCE_FILES | {"PKG-INFO", "setup.cfg"} | {
        f"{EGG_INFO}/{name}"
        for name in ("PKG-INFO", "SOURCES.txt", "dependency_links.txt", "top_level.txt")
    }
    with tarfile.open(sdist, "r:gz") as archive:
        files = source_members(archive)
        require(set(files) == expected,
                f"Unexpected sdist members: {sorted(set(files) ^ expected)}")
        for name in SOURCE_FILES:
            raw = read_member(archive, files[name])
            require(raw == (ROOT / name).read_bytes(), f"Changed sdist file: {name}")
        check_metadata(read_member(archive, files["PKG-INFO"]))
        print(f"Sdist members: {sorted(files)}", flush=True)


def digest(path: Path) -> str:
    """Return an artifact checksum."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def install_and_smoke(workspace: Path, wheel: Path) -> None:
    """Install only the local wheel and test with isolated import paths."""
    environment = workspace / "runtime"
    subprocess.run([sys.executable, "-m", "venv", str(environment)], check=True, timeout=60)
    python = environment / "bin/python"
    subprocess.run(
        [str(python), "-I", "-m", "pip", "install", "--no-index", "--no-deps", str(wheel)],
        cwd=workspace, check=True, timeout=60,
    )
    subprocess.run(
        [str(python), "-I", str(ROOT / "scripts/smoke_installed.py")],
        cwd=workspace, check=True, timeout=30,
    )
    subprocess.run([str(python), "-I", "-m", "pip", "check"],
                   cwd=workspace, check=True, timeout=30)


def main() -> None:
    """Use the existing locked tools, without any new build resolution."""
    require(sys.version_info[:2] == (3, 11), "Python 3.11 required")
    with tempfile.TemporaryDirectory(prefix="dragonpwr-package-") as directory:
        workspace = Path(directory)
        output = workspace / "dist"
        subprocess.run(
            [sys.executable, "-m", "build", "--no-isolation", "--outdir", str(output)],
            cwd=ROOT, check=True, timeout=120,
        )
        wheel = output / f"{STEM}-py3-none-any.whl"
        sdist = output / f"{STEM}.tar.gz"
        require(set(output.iterdir()) == {wheel, sdist}, "Unexpected build outputs")
        inspect_sdist(sdist)
        inspect_wheel(wheel)
        for path in (sdist, wheel):
            print(f"Artifact SHA-256 {digest(path)}  {path.name}", flush=True)
        install_and_smoke(workspace, wheel)
    print("Package verification passed", flush=True)


if __name__ == "__main__":
    main()
