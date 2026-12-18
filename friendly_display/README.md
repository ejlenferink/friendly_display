# friendly_display

MBTA bus predictions, weather, and a clock on a Waveshare Pico-ePaper 7.5" (800x480) driven by a Raspberry Pi Pico 2 W running MicroPython.

## Files

On the Pico:

```
main.py
secrets.py              WIFI_SSID, WIFI_PASSWORD
uQR.py                  optional, for the QR code panel
friendly_display/
    config.json
    gui.py              setup and main loop
    panels.py           panel types; PANEL_TYPES maps config keys to classes
    sources.py          data sources: clock, weather (Open-Meteo), MBTA
    net.py              WiFi connection, NTP, HTTP helper
    writer.py           drawing into the frame buffer
    screen.py           e-paper hardware driver
    log.py              error log
    watchdog.py         optional hang protection
    tools.py            time helpers
    arial20.py          generated font (font_to_py.py)
```

## Config

`settings.global`

| key | default | meaning |
| --- | --- | --- |
| `tick_seconds` | 60 | main loop period |
| `max_failed_rounds` | 10 | consecutive rounds with no successful network refresh before the board resets |
| `watchdog` | false | enable the hardware watchdog |
| `watchdog_seconds` | 300 | how long the main loop can stall before the watchdog resets the board |
| `debug` | false | print free memory each round |

`settings.clock`: `utc_offset_hours` is the standard-time offset; `us_dst` adds an hour during US daylight saving time.

`settings.mbta`: `base_url`, optional `api_key`.

`settings.weather`: `latitude`, `longitude`, optional `base_url`.

Each entry under `panels` is a list of panel configs. Common keys:

- `position`, `size`: in pixels
- `ticks`: refresh every N loop ticks; 0 draws once at startup
- `column_width`: one value for all columns or a list per column; a row with a single item spans the full panel width

Panel-specific keys: `mbta` takes `name`, `stops`, `routes`, `max_departures` (default 5); `weather_forecast` takes `max_days`; `qrcode` takes `scale`.

A panel whose refresh fails keeps its last data and shows "stale" in its top-right corner.

## Failure handling

- Failed requests or bad data affect only the panel involved.
- WiFi is checked before each round of network refreshes and reconnected if needed. NTP re-syncs daily.
- After `max_failed_rounds` rounds in a row where no network panel refreshed, the board resets.
- Any unhandled exception is logged, and the board resets 10 seconds later.
- With `watchdog` on, a stall longer than `watchdog_seconds`, or a lockup that stops interrupts, resets the board.

Errors and boot reasons are logged to `/errors.log`, which rotates to `/errors.log.old` at 16 KB. Repeats of the same error within 10 minutes are dropped.

## Safe mode

Press BOOTSEL within 3 seconds of reset (not while plugging in, which enters the USB bootloader) to skip starting the display. Use this to get to the REPL when the watchdog or reset loop is in the way. Interrupting from Thonny during that window also works.
