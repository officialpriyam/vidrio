"""Minimal ``fcntl`` stand-in for Windows.

Vidrio uses ``fcntl.flock`` for cross-process advisory locking of media
cache directories and upload scratch files. Windows has no ``fcntl`` module,
so this shim implements the same surface on top of ``LockFileEx`` byte-range
locks:

* ``LOCK_SH`` / ``LOCK_EX`` / ``LOCK_NB`` / ``LOCK_UN`` constants
* ``flock(file, operation)`` raising ``BlockingIOError`` for a non-blocking
  lock that is already held

Byte-range locks are mandatory on Windows, but Vidrio only ever locks the
``.lease`` / ``.download`` / ``.sync`` marker files it creates itself, never
data another program reads, so mandatory semantics do not change behaviour.

``fcntl.fcntl`` is also stubbed: the only caller resizes a pipe buffer, which
is Linux-only and already tolerates failure.
"""

from __future__ import annotations

import ctypes
import msvcrt
import os
from ctypes import wintypes

LOCK_SH = 1
LOCK_EX = 2
LOCK_NB = 4
LOCK_UN = 8

LOCKFILE_FAIL_IMMEDIATELY = 0x00000001
LOCKFILE_EXCLUSIVE_LOCK = 0x00000002
ERROR_LOCK_VIOLATION = 33


class _OVERLAPPED(ctypes.Structure):
    _fields_ = [
        ("Internal", ctypes.c_void_p),
        ("InternalHigh", ctypes.c_void_p),
        ("Offset", wintypes.DWORD),
        ("OffsetHigh", wintypes.DWORD),
        ("hEvent", wintypes.HANDLE),
    ]


_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

_LockFileEx = _kernel32.LockFileEx
_LockFileEx.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    wintypes.DWORD,
    wintypes.DWORD,
    wintypes.DWORD,
    ctypes.POINTER(_OVERLAPPED),
]
_LockFileEx.restype = wintypes.BOOL

_UnlockFileEx = _kernel32.UnlockFileEx
_UnlockFileEx.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    wintypes.DWORD,
    wintypes.DWORD,
    ctypes.POINTER(_OVERLAPPED),
]
_UnlockFileEx.restype = wintypes.BOOL


def _os_handle(file) -> int:
    fileno = file.fileno() if hasattr(file, "fileno") else file
    return msvcrt.get_osfhandle(fileno)


def flock(file, operation: int) -> None:
    """Lock or unlock ``file``; ``operation`` mirrors ``fcntl.flock``."""
    handle = _os_handle(file)
    overlapped = _OVERLAPPED()
    # One byte at a fixed offset: byte-range locks may extend past EOF, so
    # this works for the empty marker files Vidrio locks.
    overlapped.Offset = 0
    overlapped.OffsetHigh = 0

    if operation & LOCK_UN:
        _UnlockFileEx(handle, 0, 1, 0, ctypes.byref(overlapped))
        return

    flags = 0
    if operation & LOCK_NB:
        flags |= LOCKFILE_FAIL_IMMEDIATELY
    if operation & LOCK_EX:
        flags |= LOCKFILE_EXCLUSIVE_LOCK

    if not _LockFileEx(handle, flags, 0, 1, 0, ctypes.byref(overlapped)):
        error = ctypes.get_last_error()
        if error == ERROR_LOCK_VIOLATION:
            raise BlockingIOError(error, os.strerror(error))
        raise OSError(error, f"LockFileEx failed with error {error}")


def fcntl(fd, cmd, arg=0):  # noqa: A001 - mirrors the stdlib name
    """Unsupported on Windows; callers already tolerate the failure."""
    raise OSError(1, "fcntl() is not supported on Windows")
