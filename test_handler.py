"""Run with: python3 -m unittest"""
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import unittest.mock
from pathlib import Path

HANDLER = Path(__file__).resolve().parent / "claude-session-handler"
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader("handler", str(HANDLER))
handler = importlib.util.module_from_spec(importlib.util.spec_from_loader("handler", loader))
loader.exec_module(handler)

ID = "0a1b2c3d-1111-2222-3333-444455556666"


class ParseLink(unittest.TestCase):
    def test_accepts_a_session_id(self):
        for link in (f"claude-session://{ID}", f"claude-session://{ID}/", f"claude-session://{ID.upper()}"):
            self.assertEqual(handler.parse_link(link), ID)

    def test_rejects_everything_else(self):
        for rest in ("", "x", f"{ID};id>pwned", f"{ID}'", f"{ID}\n", f"{ID}\n;id", f"{ID} --help",
                     f"{ID}/x", f"{ID}//", f"{ID}?a=b", f"{ID}%20x", f"$(id){ID}", f"--{ID}", "--help",
                     f"../{ID}", "*", ID[:-1], ID + "0", ID.replace("0", "\u0660")):
            with self.subTest(rest), self.assertRaises(handler.LinkError):
                handler.parse_link("claude-session://" + rest)
        for link in (ID, f"https://{ID}", f" claude-session://{ID}"):
            with self.subTest(link), self.assertRaises(handler.LinkError):
                handler.parse_link(link)


class AppImage(unittest.TestCase):
    def test_only_appimage_libraries_are_dropped(self):
        for before, after in (("/tmp/.mount_obsidiX/usr/lib", None), ("/opt/x:/tmp/.mount_a/lib", "/opt/x"), ("/opt/x", "/opt/x")):
            with self.subTest(before), unittest.mock.patch.dict(os.environ, LD_LIBRARY_PATH=before):
                handler.drop_appimage_libraries()
                self.assertEqual(os.environ.get("LD_LIBRARY_PATH"), after)


@unittest.skipUnless(sys.platform == "linux", "real_click_test.py covers macOS and Windows")
class EndToEnd(unittest.TestCase):
    """Runs the real script with a fake home folder, terminal and claude."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.work = self.tmp / "my work's folder"
        self.log = self.tmp / "log"
        bin_dir, home = self.tmp / "bin", self.tmp / "home"
        for d in (self.work, bin_dir, home):
            d.mkdir()
        self.program(bin_dir / "claude", f'{{ pwd; printf "%s\\n" "$@"; }} > "{self.log}.part"; mv "{self.log}.part" "{self.log}"')
        self.program(bin_dir / "xterm", f'touch "{self.tmp}/opened"; shift; exec "$@"')
        self.program(bin_dir / "notify-send", "exit 0")
        (bin_dir / "env").symlink_to("/usr/bin/env")
        (bin_dir / "python3").symlink_to(sys.executable)
        for tool in ("mv", "touch", "sh"):
            (bin_dir / tool).symlink_to(f"/bin/{tool}")
        self.env = {"HOME": str(home), "PATH": str(bin_dir), "SHELL": "/bin/true"}
        self.projects = home / ".claude" / "projects"

    def program(self, path, body):
        path.write_text(f"#!/bin/sh\n{body}\n")
        path.chmod(0o755)

    def session(self, *folders, project=None):
        d = self.projects / handler.re.sub(r"[^A-Za-z0-9]", "-", str(project or folders[0]))
        d.mkdir(parents=True)
        lines = ["not json", json.dumps(["list"]), json.dumps({"type": "summary"})]
        lines += [json.dumps({"cwd": str(f)}) for f in folders]
        (d / f"{ID}.jsonl").write_text("\n".join(lines))

    def open(self, link, *options):
        return subprocess.run([str(HANDLER), *options, link], env=self.env, cwd=self.tmp,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=20)

    def assert_resumed_in(self, folder):
        for _ in range(100):
            if self.log.exists():
                break
            time.sleep(0.05)
        self.assertEqual(self.log.read_text().splitlines(), [str(folder), "--resume", ID])

    def assert_refused(self, result, message):
        self.assertEqual(result.returncode, 1)
        self.assertIn(message, result.stderr)
        time.sleep(0.2)
        self.assertFalse((self.tmp / "opened").exists(), "a terminal was opened")

    def test_resumes_in_the_sessions_own_folder(self):
        self.session(self.work)
        result = self.open(f"claude-session://{ID}")
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assert_resumed_in(self.work)

    def test_session_that_changed_folder(self):
        self.session(self.tmp, self.work, project=self.work)
        self.open(f"claude-session://{ID}")
        self.assert_resumed_in(self.work)

    def test_hostile_link_runs_nothing(self):
        self.session(self.work)
        for rest in ("x;id>pwned", f"{ID};id>pwned", f"{ID}';id>pwned;'", f"{ID}$(id>pwned)", f"{ID}`id>pwned`"):
            with self.subTest(rest):
                self.assert_refused(self.open("claude-session://" + rest), "not a valid")
                self.assertEqual(list(self.tmp.rglob("pwned")), [])

    def test_unknown_session(self):
        self.assert_refused(self.open(f"claude-session://{ID}"), "not on this computer")

    def test_missing_folder_falls_back_to_home(self):
        self.session(self.tmp / "gone")
        self.open(f"claude-session://{ID}")
        self.assert_resumed_in(self.env["HOME"])

    def test_error_is_shown_when_notifications_fail(self):
        self.program(self.tmp / "bin" / "notify-send", "exit 127")
        self.program(self.tmp / "bin" / "zenity", f'printf "%s\\n" "$@" > "{self.tmp}/dialog"')
        self.assert_refused(self.open("claude-session://x"), "not a valid")
        self.assertIn("not a valid", (self.tmp / "dialog").read_text())

    def test_unknown_terminal(self):
        self.session(self.work)
        self.assert_refused(self.open(f"claude-session://{ID}", "--terminal", "sh"), "Unknown terminal")


if __name__ == "__main__":
    unittest.main()
