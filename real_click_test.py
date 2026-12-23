"""Open real links through the operating system, after running the installer.

For throwaway CI machines only: it puts a stand-in claude and a session in the
real home folder.
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

if not os.environ.get("CI"):
    sys.exit("This changes your home folder. It is meant for CI machines.")

ID = "0a1b2c3d-1111-2222-3333-444455556666"
HOME = Path.home()
LOG = HOME / "claude-was-started"
WINDOWS = sys.platform == "win32"

work = HOME / "my work's folder"
work.mkdir()
project = HOME / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(work))
project.mkdir(parents=True)
(project / f"{ID}.jsonl").write_text(json.dumps({"cwd": str(work)}) + "\n")

if WINDOWS:
    claude = HOME / "AppData/Roaming/npm/claude.cmd"
    body = f'@echo off\n(echo %CD%\necho %*) > "{LOG}.part"\nmove "{LOG}.part" "{LOG}" > nul\n'
else:
    claude = HOME / ".local/bin/claude"
    body = f'#!/bin/sh\n{{ pwd; echo "$@"; }} > "{LOG}.part"\nmv "{LOG}.part" "{LOG}"\n'
claude.parent.mkdir(parents=True, exist_ok=True)
assert not claude.exists(), f"{claude} already exists"
claude.write_text(body)
claude.chmod(0o755)


def click(link):
    print("opening", link, flush=True)
    try:
        if WINDOWS:
            os.startfile(link)
        else:
            subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", link], timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        print("  ", e)


def started(seconds):
    end = time.time() + seconds
    while time.time() < end:
        if LOG.exists():
            lines = [line.strip() for line in LOG.read_text().splitlines()]
            LOG.unlink()
            return lines
        time.sleep(0.2)
    return None


def check_good_link():
    click(f"claude-session://{ID}")
    result = started(60)
    print("   claude got", result, flush=True)
    assert result == [str(work), f"--resume {ID}"], result


check_good_link()
for rest in (f"{ID};echo>pwned", f"{ID}&echo>pwned", f"{ID}$(echo>pwned)", f"{ID}'&echo>pwned'",
             f'{ID}" --run {ID}', f"{ID}%22%20--run%20{ID}", f"x%22&echo>pwned&%22"):
    click("claude-session://" + rest)
assert started(10) is None, "a hostile link started claude"
found = [p for folder in (HOME, work, Path.cwd()) for p in folder.glob("pwned*")]
assert not found, found
check_good_link()
print("OK")
