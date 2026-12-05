"""Desktop CPython tests for the parts of MeshCoreManager that need no radio.

Run:  PYTHONPATH=org.fri3d.meshcore python3 tests/test_meshcore_manager.py

The manager imports `machine` and `mpos` when it can and falls back to "simulation mode"
without them, so these run on a desktop.
"""

import time

if not hasattr(time, "ticks_ms"):          # MicroPython API, absent on desktop CPython
    time.ticks_ms = lambda: int(time.time() * 1000)
    time.ticks_diff = lambda a, b: a - b

from meshcore_manager import MeshCoreManager


def _assert(c, m=""):
    if not c:
        raise AssertionError(m)


def _fresh():
    MeshCoreManager._instance = None
    return MeshCoreManager.get_instance()


def test_reinit_waits_for_a_running_bringup():
    m = _fresh()
    m._bringup_in_progress = True          # the radio init thread is configuring the chip
    m._attempt_reinit(10 ** 12)            # far past the rate limit (which is 0 before the first)
    _assert(m._reinit_count == 0, "the watchdog reset the radio under a running bring-up")
    m._bringup_in_progress = False
    m._attempt_reinit(10 ** 12)            # (fails on a desktop: no radio. That is fine)
    _assert(m._reinit_count == 1)
    _assert(m._bringup_in_progress is False, "the flag must be released after a failed re-init")
    m._attempt_reinit(10 ** 12)            # within the back-off window: rate limited
    _assert(m._reinit_count == 1)
    print("re-init vs bring-up: ok")


if __name__ == "__main__":
    n = 0
    for name, fn in sorted(list(globals().items())):
        if name.startswith("test_") and callable(fn):
            fn()
            n += 1
    print("%d/%d tests passed" % (n, n))
