import gc
import os
import sys
import time
import machine

PATH = "errors.log"
MAX_BYTES = 16384
REPEAT_SECONDS = 600

_last_key = None
_last_ms = 0


def info(msg):
    print(msg)


def error(err, context=""):
    global _last_key, _last_ms
    key = context + repr(err)
    now = time.ticks_ms()
    if key == _last_key and time.ticks_diff(now, _last_ms) < REPEAT_SECONDS * 1000:
        return
    _last_key, _last_ms = key, now
    _record("%s mem=%d %s" % (_stamp(), gc.mem_free(), context), err)


def boot():
    names = {}
    for name in ("PWRON_RESET", "HARD_RESET", "WDT_RESET", "DEEPSLEEP_RESET", "SOFT_RESET"):
        if hasattr(machine, name):
            names[getattr(machine, name)] = name
    cause = machine.reset_cause()
    _record("%s mem=%d boot" % (_stamp(), gc.mem_free()), "reset cause %s" % names.get(cause, cause))


def _record(header, err):
    print(header)
    _emit(err, sys.stdout)
    try:
        _rotate()
        with open(PATH, "a") as f:
            f.write(header + "\n")
            _emit(err, f)
    except Exception:
        pass


def _emit(err, f):
    if isinstance(err, BaseException):
        sys.print_exception(err, f)
    else:
        f.write(str(err) + "\n")


def _rotate():
    try:
        if os.stat(PATH)[6] < MAX_BYTES:
            return
    except OSError:
        return
    try:
        os.remove(PATH + ".old")
    except OSError:
        pass
    os.rename(PATH, PATH + ".old")


def _stamp():
    return "%04d-%02d-%02d %02d:%02d:%02dZ" % time.gmtime()[:6]
