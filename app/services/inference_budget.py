"""Serialize heavy inference and release idle isolated vision workers for the LLM."""
from functools import wraps
from threading import RLock
from weakref import WeakSet

HEAVY_LOCK=RLock()
WORKERS=WeakSet()


def serialized(function):
    @wraps(function)
    def run(*args,**kwargs):
        with HEAVY_LOCK:return function(*args,**kwargs)
    return run


def release_idle_workers():
    # Caller holds HEAVY_LOCK, so no worker can be doing inference here.
    for worker in list(WORKERS):worker.close()
