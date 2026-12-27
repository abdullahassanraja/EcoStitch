"""Small standard-library Windows memory snapshot; no new monitoring dependency."""
import ctypes
import os


def snapshot():
    if os.name!='nt':return dict(rss_mb=None,available_mb=None,total_mb=None)
    try:
        size=ctypes.c_size_t;dword=ctypes.c_ulong
        class Memory(ctypes.Structure):
            _fields_=[('length',dword),('load',dword)]+[(name,ctypes.c_ulonglong) for name in
                ('total','available','page_total','page_available','virtual_total','virtual_available','extended')]
        class Process(ctypes.Structure):
            _fields_=[('cb',dword),('faults',dword)]+[(name,size) for name in
                ('peak_rss','rss','peak_paged','paged','peak_nonpaged','nonpaged','pagefile','peak_pagefile','private')]
        memory=Memory();memory.length=ctypes.sizeof(memory)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):raise OSError('Memory snapshot unavailable')
        ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
        process=Process();process.cb=ctypes.sizeof(process)
        ok=ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(ctypes.windll.kernel32.GetCurrentProcess()),ctypes.byref(process),process.cb)
        if not ok:raise OSError('Process memory snapshot unavailable')
        return dict(rss_mb=round(process.rss/1048576,2),available_mb=round(memory.available/1048576,2),total_mb=round(memory.total/1048576,2))
    except (AttributeError,OSError):return dict(rss_mb=None,available_mb=None,total_mb=None)
