"""The four LEDs on the board and how they are driven.

Modes (dashboard "Connected components"):
    MANUAL - default. Each LED is switched on/off by the dashboard (LED command).
             All LEDs are off after every boot.
    AUTO   - the LED chase: one LED at a time, in order, LED_CHASE_STEP_MS each.
    SENSOR - LEDs blink against the saved benchmarks:
               temperature above benchmark -> red blinks, below -> green blinks
               humidity    above benchmark -> blue blinks, below -> white blinks
             Equal, no benchmark or no reading for SENSOR_LED_STALE_MS -> off.
             On this board the "blue" channel (GPIO 19) is the physical WHITE LED
             and the "white" channel (GPIO 22) the physical BLUE LED, so humidity
             above blinks channel 3 and below channel 2 (SENSOR_LED_* below).

Benchmarks are set with SET_BENCHMARKS and saved to BENCHMARK_FILE (survive reboots).

Switching mode turns every LED off first. Individual LED commands are only
accepted in MANUAL mode. Same protocol as the C++ firmware (led_controller.h).

Pins come from config.LED_PINS (red, green, blue, white); default (5, 18, 19, 22).
"""

import json
import time

from machine import Pin, Timer

import config

NAMES = ("red", "green", "blue", "white")
MODES = ("MANUAL", "AUTO", "SENSOR")

LED_PINS = getattr(config, "LED_PINS", (5, 18, 19, 22))
LED_CHASE_STEP_MS = getattr(config, "LED_CHASE_STEP_MS", 1000)
SENSOR_LED_BLINK_MS = getattr(config, "SENSOR_LED_BLINK_MS", 500)
SENSOR_LED_STALE_MS = getattr(config, "SENSOR_LED_STALE_MS", 30000)
SENSOR_LED_TEMP_ABOVE = getattr(config, "SENSOR_LED_TEMP_ABOVE", 0)  # red
SENSOR_LED_TEMP_BELOW = getattr(config, "SENSOR_LED_TEMP_BELOW", 1)  # green
SENSOR_LED_HUM_ABOVE = getattr(config, "SENSOR_LED_HUM_ABOVE", 3)    # physical blue LED
SENSOR_LED_HUM_BELOW = getattr(config, "SENSOR_LED_HUM_BELOW", 2)    # physical white LED
BENCHMARK_FILE = getattr(config, "BENCHMARK_FILE", "/benchmarks.json")


class LedController:

    def __init__(self):
        if len(LED_PINS) != len(NAMES):
            raise ValueError("LED_PINS must list 4 pins: red, green, blue, white")

        # every LED starts off
        self.pins = [Pin(p, Pin.OUT, value=0) for p in LED_PINS]
        self.on = [False] * len(NAMES)
        self.mode = "MANUAL"
        self._chase_index = -1
        self._step_start = 0  # ticks_ms when _chase_index lit
        self._timer = Timer(0)
        self.bench_temp = None
        self.bench_hum = None
        self._last_temp = None
        self._last_hum = None
        self._last_reading = None  # ticks_ms of the last good reading
        self._temp_led = -1
        self._hum_led = -1
        self._blink_on = False
        self._load_benchmarks()
        print("LEDs off, mode MANUAL (pins", LED_PINS, ")")

    @staticmethod
    def index_of(name):
        name = str(name or "").lower()
        return NAMES.index(name) if name in NAMES else -1

    def set_mode(self, mode):
        mode = str(mode or "").upper()
        if mode not in MODES:
            return False

        self._timer.deinit()
        self.mode = mode
        self._chase_index = -1
        self._all_off()

        if mode == "AUTO":
            self._chase_step()  # first LED on right away
            self._timer.init(period=LED_CHASE_STEP_MS, mode=Timer.PERIODIC, callback=self._chase_step)
        elif mode == "SENSOR":
            self._blink_on = False
            self._blink_step()  # first blink right away
            self._timer.init(period=SENSOR_LED_BLINK_MS, mode=Timer.PERIODIC, callback=self._blink_step)

        print("LED mode:", mode)
        return True

    def set_led(self, index, on):
        """MANUAL mode only; False otherwise."""
        if self.mode != "MANUAL" or not 0 <= index < len(NAMES):
            return False
        self._write(index, on)
        print(NAMES[index], "LED", "ON" if on else "OFF")
        return True

    def describe(self):
        """mode + leds; in AUTO also "chase": the LED lit now (0 = red .. 3 = white) and how long
        ago it lit, so the dashboard can follow the chase in real time between heartbeats."""
        report = {"mode": self.mode, "leds": {NAMES[i]: self.on[i] for i in range(len(NAMES))}}
        if self.mode == "AUTO" and self._chase_index >= 0:
            report["chase"] = {
                "index": self._chase_index,
                "step_ms": LED_CHASE_STEP_MS,
                "elapsed_ms": time.ticks_diff(time.ticks_ms(), self._step_start)
            }
        report["benchmarks"] = {"temperature": self.bench_temp, "humidity": self.bench_hum}
        if self.mode == "SENSOR":
            fresh = self._fresh()
            report["sensor"] = {
                "blink": [NAMES[i] for i in (self._temp_led, self._hum_led) if i >= 0],
                "period_ms": SENSOR_LED_BLINK_MS,
                "temperature": self._compare(self._last_temp, self.bench_temp, fresh),
                "humidity": self._compare(self._last_hum, self.bench_hum, fresh)
            }
        return report

    # ---------------------------------------------------------- sensor mode

    def _load_benchmarks(self):
        try:
            with open(BENCHMARK_FILE) as file:
                data = json.loads(file.read())
            self.bench_temp = data.get("temperature")
            self.bench_hum = data.get("humidity")
        except (OSError, ValueError):
            pass
        print("Benchmarks:", self.bench_temp, self.bench_hum)

    def set_benchmarks(self, temperature, humidity):
        self.bench_temp = temperature
        self.bench_hum = humidity
        self._update_targets()
        try:
            with open(BENCHMARK_FILE, "w") as file:
                file.write(json.dumps({"temperature": temperature, "humidity": humidity}))
        except OSError as error:
            print("Benchmark save error:", error)
        print("Benchmarks set:", temperature, humidity)

    def on_reading(self, temperature, humidity):
        self._last_temp = temperature
        self._last_hum = humidity
        self._last_reading = time.ticks_ms()
        self._update_targets()

    def _fresh(self):
        return self._last_reading is not None and time.ticks_diff(time.ticks_ms(), self._last_reading) < SENSOR_LED_STALE_MS

    @staticmethod
    def _compare(value, bench, fresh):
        if bench is None:
            return "UNSET"
        if not fresh or value is None:
            return "NO_DATA"
        return "ABOVE" if value > bench else "BELOW" if value < bench else "EQUAL"

    def _update_targets(self):
        if self.mode != "SENSOR":
            self._temp_led = self._hum_led = -1
            return
        fresh = self._fresh()
        t = self._compare(self._last_temp, self.bench_temp, fresh)
        h = self._compare(self._last_hum, self.bench_hum, fresh)
        temp = SENSOR_LED_TEMP_ABOVE if t == "ABOVE" else SENSOR_LED_TEMP_BELOW if t == "BELOW" else -1
        hum = SENSOR_LED_HUM_ABOVE if h == "ABOVE" else SENSOR_LED_HUM_BELOW if h == "BELOW" else -1
        if (temp, hum) != (self._temp_led, self._hum_led):
            for i in range(len(NAMES)):
                if i not in (temp, hum):
                    self._write(i, False)
            self._temp_led, self._hum_led = temp, hum

    def _blink_step(self, _timer=None):
        if self.mode != "SENSOR":
            return
        self._update_targets()  # also turns everything off once readings go stale
        self._blink_on = not self._blink_on
        for i in (self._temp_led, self._hum_led):
            if i >= 0:
                self._write(i, self._blink_on)

    def _chase_step(self, _timer=None):
        if self.mode != "AUTO":
            return
        prev = self._chase_index
        self._chase_index = (self._chase_index + 1) % len(NAMES)
        # next LED on first, then the previous one off: no gap with all LEDs dark
        self._write(self._chase_index, True)
        self._step_start = time.ticks_ms()
        if prev >= 0:
            self._write(prev, False)

    def _all_off(self):
        for i in range(len(NAMES)):
            self._write(i, False)

    def _write(self, index, on):
        self.pins[index].value(1 if on else 0)
        self.on[index] = bool(on)
