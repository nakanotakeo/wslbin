"""CLI regression tests using executable/LibreOffice stand-ins (no Windows needed).

Run from the repository root: python3 -m unittest discover -s tests -v
"""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "ProCexec.sh"


class ProCexecTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.build = self.root / "build"
        self.build.mkdir()
        for name in ("A", "B"):
            (self.build / f"{name}.c").write_text(f"// source {name}\n", encoding="utf-8")
            executable = self.build / f"{name}.exe"
            executable.write_text(
                '#!/bin/bash\n'
                'payload=$(cat)\n'
                'printf "%s:%s\\n" "${0##*/}" "$payload" >> "$TEST_RUNS"\n'
                'printf "payload=<%s>\\n" "$payload"\n'
                'printf "cwd=%s\\n" "$PWD"\n'
                'printf "stderr-marker\\n" >&2\n'
                'if [[ $payload == FAIL ]]; then exit 7; fi\n',
                encoding="utf-8",
            )
            executable.chmod(0o755)
        (self.root / "first.txt").write_text("FIRST\n", encoding="utf-8")
        (self.root / "second.txt").write_text("SECOND\n", encoding="utf-8")
        self.bin = self.root / "bin"
        self.bin.mkdir()
        libreoffice = self.bin / "libreoffice"
        libreoffice.write_text(
            '#!/bin/bash\nprintf "%s\\n" "$*" >> "$TEST_PDF_CALLS"\nexit 0\n',
            encoding="utf-8",
        )
        libreoffice.chmod(0o755)
        self.env = dict(
            os.environ,
            PATH=f"{self.bin}:{os.environ['PATH']}",
            TEST_RUNS=str(self.root / "runs.txt"),
            TEST_PDF_CALLS=str(self.root / "pdf-calls.txt"),
        )

    def run_script(self, *args):
        return subprocess.run(
            ["bash", str(SCRIPT), *args],
            cwd=self.root, env=self.env, input="UNEXPECTED KEYBOARD INPUT\n",
            text=True, capture_output=True, timeout=10,
        )

    def runs(self):
        return (self.root / "runs.txt").read_text(encoding="utf-8").splitlines()

    def log(self):
        return (self.root / "exec.log").read_text(encoding="utf-8")

    def test_default_eof(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.runs(), ["A.exe:", "B.exe:"])
        self.assertIn("[Stdin: none (EOF)]", self.log())

    def test_one_input_remains_one_session(self):
        result = self.run_script("--stdin=first.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.runs(), ["A.exe:FIRST", "B.exe:FIRST"])
        self.assertNotIn("session 2/2", self.log())

    def test_two_fresh_sessions_per_binary_and_one_pdf_conversion(self):
        result = self.run_script("--stdin=first.txt", "--stdin2=second.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.runs(), ["A.exe:FIRST", "A.exe:SECOND", "B.exe:FIRST", "B.exe:SECOND"])
        log = self.log()
        self.assertEqual(log.count("// source A"), 1)
        self.assertEqual(log.count("// source B"), 1)
        self.assertEqual(log.count("session 1/2"), 2)
        self.assertEqual(log.count("session 2/2"), 2)
        self.assertEqual(log.count("stderr-marker"), 4)
        self.assertEqual(log.count(f"cwd={self.build}"), 4)
        self.assertEqual(log.count("[Exit status: 0]"), 4)
        self.assertIn(str(self.root / "first.txt"), log)
        self.assertIn(str(self.root / "second.txt"), log)
        calls = (self.root / "pdf-calls.txt").read_text().splitlines()
        self.assertEqual(len(calls), 1)
        self.assertIn("Text (encoded):UTF8,LF,IPA Gothic,ja-JP", calls[0])

    def test_separate_arguments_spaces_and_reversed_options(self):
        self.build.rename(self.root / "build files")
        (self.root / "second.txt").rename(self.root / "second input.txt")
        result = self.run_script("build files", "--stdin2", "second input.txt", "--stdin", "first.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.runs(), ["A.exe:FIRST", "A.exe:SECOND", "B.exe:FIRST", "B.exe:SECOND"])

    def assert_rejected_before_execution(self, *args):
        (self.root / "exec.log").write_text("previous log", encoding="utf-8")
        result = self.run_script(*args)
        self.assertEqual(result.returncode, 2, (args, result.stderr))
        self.assertEqual(self.log(), "previous log")
        self.assertFalse((self.root / "runs.txt").exists())
        self.assertFalse((self.root / "pdf-calls.txt").exists())

    def test_stdin2_requires_stdin(self):
        self.assert_rejected_before_execution("--stdin2=second.txt")

    def test_invalid_second_input_options(self):
        for args in (
            ("--stdin=first.txt", "--stdin2="),
            ("--stdin=first.txt", "--stdin2"),
            ("--stdin=first.txt", "--stdin2", "--help"),
            ("--stdin=first.txt", "--stdin2=second.txt", "--stdin2=second.txt"),
            ("--stdin=first.txt", "--stdin2=missing.txt"),
            ("--stdin=first.txt", "--stdin2=build"),
        ):
            with self.subTest(args=args):
                self.assert_rejected_before_execution(*args)

    def test_second_input_cannot_alias_log(self):
        (self.root / "exec.log").write_text("previous log", encoding="utf-8")
        os.link(self.root / "exec.log", self.root / "input-alias.txt")
        self.assert_rejected_before_execution("--stdin=first.txt", "--stdin2=input-alias.txt")

    def test_both_sessions_and_later_programs_run_after_failure(self):
        (self.root / "first.txt").write_text("FAIL\n", encoding="utf-8")
        result = self.run_script("--stdin=first.txt", "--stdin2=second.txt")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(self.runs(), ["A.exe:FAIL", "A.exe:SECOND", "B.exe:FAIL", "B.exe:SECOND"])
        self.assertEqual(self.log().count("[Exit status: 7]"), 2)
        self.assertEqual(self.log().count("[Exit status: 0]"), 2)

    def test_failure_only_in_second_session_is_reported(self):
        (self.root / "second.txt").write_text("FAIL\n", encoding="utf-8")
        result = self.run_script("--stdin=first.txt", "--stdin2=second.txt")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(len(self.runs()), 4)
        self.assertEqual(self.log().count("[Exit status: 7]"), 2)

    def test_missing_executable_is_skipped_once(self):
        (self.build / "A.exe").unlink()
        result = self.run_script("--stdin=first.txt", "--stdin2=second.txt")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(self.runs(), ["B.exe:FIRST", "B.exe:SECOND"])
        self.assertEqual(self.log().count("[Skipped: executable not found]"), 1)

    def test_second_input_can_be_empty(self):
        (self.root / "second.txt").write_text("", encoding="utf-8")
        result = self.run_script("--stdin=first.txt", "--stdin2=second.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.runs(), ["A.exe:FIRST", "A.exe:", "B.exe:FIRST", "B.exe:"])

    def test_help_describes_second_input(self):
        result = self.run_script("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--stdin2=FILE", result.stdout)
        self.assertFalse((self.root / "exec.log").exists())


if __name__ == "__main__":
    unittest.main()
