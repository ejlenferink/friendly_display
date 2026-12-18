import time
import machine
import rp2

SAFE_MODE_WINDOW_MS = 3000


def safe_mode_requested():
    deadline = time.ticks_add(time.ticks_ms(), SAFE_MODE_WINDOW_MS)
    while time.ticks_diff(deadline, time.ticks_ms()) > 0:
        if rp2.bootsel_button():
            return True
        time.sleep_ms(50)
    return False


if safe_mode_requested():
    print("safe mode: display not started")
else:
    try:
        from friendly_display import GUI
        GUI().run()
    except Exception as e:
        try:
            from friendly_display import log
            log.error(e, "fatal")
        except Exception:
            pass
        time.sleep(10)
        machine.reset()
