"""Operating-system differences in one place (macOS, Linux, Windows).

macOS keeps exactly the behaviour the factory always had; Linux uses the same POSIX calls;
Windows gets equivalents. Standard library only.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

IS_WINDOWS = os.name == "nt"
IS_MAC = sys.platform == "darwin"


# ───────────────────────────── processes ─────────────────────────────

def pid_alive(pid: int) -> bool:
    """True while the process runs. Never signals it (os.kill(pid, 0) KILLS a process on Windows)."""
    if not pid:
        return False
    if IS_WINDOWS:
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, int(pid))          # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(k32.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
        finally:
            k32.CloseHandle(h)
    try:   # a finished run is our zombie child until reaped, and kill(pid, 0) still succeeds on it
        if os.waitpid(pid, os.WNOHANG)[0] == pid:
            return False
    except ChildProcessError:
        pass
    except OSError:
        pass
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def kill_tree(pid: int) -> bool:
    """Kill a run and everything it started (claude session, gradle, git…)."""
    if not pid:
        return False
    if IS_WINDOWS:
        r = subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"], capture_output=True)
        return r.returncode == 0
    import signal
    try:
        os.killpg(os.getpgid(pid), signal.SIGKILL)
        return True
    except (ProcessLookupError, PermissionError, OSError):
        return False


def kill_matching(fragment: str) -> None:
    """Kill every process whose command line contains `fragment` (like pkill -f)."""
    if not fragment:
        return
    if IS_WINDOWS:
        frag = fragment.replace("'", "''").replace("[", "`[").replace("]", "`]")
        ps = ("Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*" + frag + "*' -and "
              "$_.ProcessId -ne $PID } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force "
              "-ErrorAction SilentlyContinue }")
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True)
        return
    subprocess.run(["pkill", "-9", "-f", fragment], capture_output=True)


# ───────────────────────────── files & paths ─────────────────────────────

def temp_root() -> str:
    """Where run worktrees go: /tmp on macOS/Linux (as before), the user temp folder on Windows."""
    return tempfile.gettempdir() if IS_WINDOWS else "/tmp"


def open_path(path: str) -> None:
    """Open a file or folder with the desktop's default app."""
    if IS_WINDOWS:
        os.startfile(path)  # noqa: S606 — a local path the server produced
    elif IS_MAC:
        subprocess.Popen(["open", path])
    elif shutil.which("xdg-open"):
        subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def restrict_to_owner(path: str) -> None:
    """chmod 600 (POSIX). On Windows remove inherited access and grant only the current user,
    which OpenSSH requires before it will use a private key."""
    if not IS_WINDOWS:
        os.chmod(path, 0o600)
        return
    user = os.environ.get("USERNAME", "")
    if user:
        subprocess.run(["icacls", path, "/inheritance:r", "/grant:r", f"{user}:F"], capture_output=True)


class FileLock:
    """Exclusive lock on a file, waiting up to `timeout` seconds. `acquired` tells if it was taken."""

    def __init__(self, path, timeout: float = 120):
        self.path, self.timeout, self.acquired, self._f = str(path), timeout, False, None

    def __enter__(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        self._f = open(self.path, "a+")
        start = time.time()
        while True:
            try:
                if IS_WINDOWS:
                    import msvcrt
                    self._f.seek(0)
                    msvcrt.locking(self._f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self._f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.acquired = True
                return self
            except OSError:
                if time.time() - start > self.timeout:
                    return self
                time.sleep(1)

    def __exit__(self, *exc):
        try:
            if self.acquired:
                if IS_WINDOWS:
                    import msvcrt
                    self._f.seek(0)
                    msvcrt.locking(self._f.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self._f, fcntl.LOCK_UN)
        finally:
            self._f.close()
        return False


# ───────────────────────────── keep awake ─────────────────────────────

class _AwakeThread:
    """Windows: hold SetThreadExecutionState until the deadline. Has poll() like a Popen."""

    def __init__(self, seconds: int):
        self._done = threading.Event()
        self._t = threading.Thread(target=self._run, args=(seconds,), daemon=True)
        self._t.start()

    def _run(self, seconds: int) -> None:
        import ctypes
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        k32 = ctypes.windll.kernel32
        k32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
        self._done.wait(seconds)
        k32.SetThreadExecutionState(ES_CONTINUOUS)

    def poll(self):
        return None if self._t.is_alive() else 0


def keep_awake(seconds: int):
    """Keep the computer from sleeping for `seconds`. Returns an object with poll() (None while
    active), or None when the OS offers no way to do it."""
    seconds = max(60, int(seconds))
    try:
        if IS_MAC:   # -s: honoured on mains power only
            return subprocess.Popen(["/usr/bin/caffeinate", "-s", "-t", str(seconds)],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if IS_WINDOWS:
            return _AwakeThread(seconds)
        if shutil.which("systemd-inhibit"):
            return subprocess.Popen(["systemd-inhibit", "--what=sleep:idle", "--who=Bug Factory",
                                     "--why=Scheduler window", "--mode=block", "sleep", str(seconds)],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return None
    return None
