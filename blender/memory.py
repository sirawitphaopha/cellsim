"""เพดานแรมของ Blender เบื้องหลัง เกินแล้วออกเองทันที เครื่องแรม 8 GB จะได้ไม่ค้าง"""
import ctypes
import ctypes.wintypes as wt
import os
import threading
import time


class _Counters(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("faults", wt.DWORD)] + [(n, ctypes.c_size_t) for n in
                ("peak", "rss", "a", "b", "c", "d", "private", "peak_private")]


class _Status(ctypes.Structure):
    _fields_ = [("length", wt.DWORD), ("load", wt.DWORD)] + [(n, ctypes.c_ulonglong) for n in ("total", "avail", "a", "b", "c", "d", "e")]


_k = ctypes.WinDLL("kernel32")
_k.GetCurrentProcess.restype = wt.HANDLE
_k.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(_Counters), wt.DWORD]


def used():
    c = _Counters()
    c.cb = ctypes.sizeof(c)
    _k.K32GetProcessMemoryInfo(_k.GetCurrentProcess(), ctypes.byref(c), c.cb)
    return c.private // 1048576


def free():
    s = _Status()
    s.length = ctypes.sizeof(s)
    _k.GlobalMemoryStatusEx(ctypes.byref(s))
    return s.avail // 1048576


def guard(cap=1700, floor=550):
    """เฝ้าทุกหนึ่งในสี่วินาที"""
    def loop():
        top = 0
        while True:
            if used() > top + 200:
                top = used()
                note("ขึ้นถึง")
            if used() > cap or free() < floor:
                print(f"ส่งออก Error หยุดเอง ใช้ไป {used()} MB แรมว่าง {free()} MB", flush=True)
                os._exit(75)
            time.sleep(0.25)
    threading.Thread(target=loop, daemon=True).start()


_T0 = time.time()


def note(what):
    print(f"ส่งออก {time.time() - _T0:.0f}s {what} ใช้ {used()} MB แรมว่าง {free()} MB", flush=True)
