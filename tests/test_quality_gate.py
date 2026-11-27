"""Negative controls for the repository-owned quality gate."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class QualityGateTests(unittest.TestCase):
    """The gate must fail rather than silently ignore malformed input."""

    def test_rule_zero(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q", directory], check=True)
            source = root / "text with spaces.md"
            source.write_text("valid - punctuation\n", encoding="utf-8")
            subprocess.run(["git", "-C", directory, "add", "--", source.name], check=True)
            command = [sys.executable, str(ROOT / "scripts/check_rule_zero.py")]
            self.assertEqual(subprocess.run(command, cwd=root, check=False).returncode, 0)
            for character in (chr(0x2013), chr(0x2014)):
                with self.subTest(character=ord(character)):
                    source.write_text(character, encoding="utf-8")
                    result = subprocess.run(command, cwd=root, capture_output=True, check=False)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(b"forbidden punctuation", result.stderr)

    def test_gate_propagates_failure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            fake = Path(directory) / "python"
            fake.write_text('#!/bin/sh\nif [ "$1" = "-c" ]; then exit 0; fi\nexit 23\n')
            fake.chmod(0o700)
            env = {**os.environ, "PYTHON": str(fake)}
            result = subprocess.run(
                ["bash", str(ROOT / "scripts/check.sh")], env=env, check=False,
            )
            self.assertEqual(result.returncode, 23)

    def test_shellcheck_uses_selected_environment(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            selected = root / "selected"
            selected.mkdir()
            fake = selected / "python"
            fake.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            fake.chmod(0o700)
            locked = selected / "shellcheck"
            locked.write_text("#!/bin/sh\nexit 29\n", encoding="utf-8")
            locked.chmod(0o700)
            ambient = root / "shellcheck"
            ambient.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            ambient.chmod(0o700)
            env = {**os.environ, "PYTHON": str(fake), "PATH": f"{root}:{os.environ['PATH']}"}
            result = subprocess.run(
                ["bash", str(ROOT / "scripts/check.sh")], env=env, check=False,
            )
            self.assertEqual(result.returncode, 29)
