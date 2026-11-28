"""One Accipio per config folder (code review card 134).

Each browser click is its own native-host process, and the pipe only answers once a window is up, so two clicks while
Accipio starts used to start two Accipios on one queue.db and one aria2 session. This lock is taken before anything is
opened: a named mutex on Windows (gone with the process, even after a crash), an flock on ``accipio.lock`` elsewhere.
"""
from __future__ import annotations

import hashlib
import os
import sys
from typing import Optional

ERROR_ALREADY_EXISTS = 183


class Lock:
    def __init__(self, handle):
        self._handle = handle

    def release(self) -> None:
        if self._handle is None:
            return
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.kernel32.CloseHandle(self._handle)
        else:
            self._handle.close()
        self._handle = None


def name_for(folder: str) -> str:
    tag = hashlib.sha256(os.path.abspath(folder).lower().encode()).hexdigest()[:16]
    return f"Local\\Accipio-{tag}"


def acquire(folder: str) -> Optional[Lock]:
    """The lock for this config folder, or None when another Accipio already holds it. Keep the Lock for as long
    as the program runs."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.CreateMutexW.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR)
        handle = kernel32.CreateMutexW(None, False, name_for(folder))
        if not handle:
            return Lock(None)                     # no mutex to be had: never stop the app over it
        if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
            kernel32.CloseHandle(handle)
            return None
        return Lock(handle)
    import fcntl
    os.makedirs(folder, exist_ok=True)
    handle = open(os.path.join(folder, "accipio.lock"), "a+")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return Lock(handle)
