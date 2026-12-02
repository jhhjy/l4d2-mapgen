# -*- coding: utf-8 -*-
"""R236：读取游戏进程与当前进程的完整性级别。"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from r126_capture import find_window

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
advapi32 = ctypes.windll.advapi32
TOKEN_QUERY = 0x0008
TokenIntegrityLevel = 25


class SID_AND_ATTR(ctypes.Structure):
    """SID 与属性。"""
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", wintypes.DWORD)]


class TOKEN_MANDATORY_LABEL(ctypes.Structure):
    """完整性标签。"""
    _fields_ = [("Label", SID_AND_ATTR)]


def il(pid: int) -> int:
    """取进程完整性 RID。"""
    h = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return -1
    tok = wintypes.HANDLE()
    if not advapi32.OpenProcessToken(h, TOKEN_QUERY, ctypes.byref(tok)):
        return -2
    size = wintypes.DWORD()
    advapi32.GetTokenInformation(tok, TokenIntegrityLevel, None, 0, ctypes.byref(size))
    buf = ctypes.create_string_buffer(size.value)
    if not advapi32.GetTokenInformation(tok, TokenIntegrityLevel, buf, size, ctypes.byref(size)):
        return -3
    label = ctypes.cast(buf, ctypes.POINTER(TOKEN_MANDATORY_LABEL)).contents
    sid = label.Label.Sid
    count = ctypes.cast(sid, ctypes.POINTER(ctypes.c_ubyte))[1]
    sub = ctypes.cast(
        ctypes.addressof(ctypes.cast(sid, ctypes.POINTER(ctypes.c_ubyte)).contents) + 8,
        ctypes.POINTER(wintypes.DWORD),
    )
    return int(sub[count - 1])


def main() -> None:
    """打印完整性。"""
    hwnd = find_window()
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    print("game_pid", pid.value, "game_il", hex(il(pid.value)))
    print("self_pid", kernel32.GetCurrentProcessId(), "self_il", hex(il(kernel32.GetCurrentProcessId())))


if __name__ == "__main__":
    main()
