import json
import time

import machine
from machine import Pin

import remote_repl
from config import (
    DEVICE_ID,
    MQTT_ACK_TOPIC,
    POWER_LED_PIN,
    POWER_STATE_FILE,
    RESTART_STATE_FILE,
    RESTART_GUARD_SECONDS
)

MAX_QUEUE = 10
RECENT_IDS = 20


class CommandHandler:
    """Commands from the SensorOps dashboard on MQTT_COMMAND_TOPIC.

    TURN_ON / TURN_OFF  -> switch between active and standby, ack on MQTT_ACK_TOPIC
                           {"command": "TURN_OFF", "status": "SUCCESS", "power": "OFF", ...}
    EXEC                -> run MicroPython code (Device console, over Wi-Fi) via
                           remote_repl, reply on <base>/repl
    RESTART / REBOOT    -> ack, publish OFFLINE, then reboot the device
    LED                 -> {"command":"LED","led":"red|green|blue|white","state":"ON|OFF"}
                           MANUAL mode only (REJECTED otherwise)
    SET_MODE            -> {"command":"SET_MODE","mode":"MANUAL|AUTO|SENSOR"}
                           LED acks also carry "mode" and "leds" (see led_controller.py)
    SET_BENCHMARKS      -> {"command":"SET_BENCHMARKS","temperature":25.5,"humidity":60}
                           null clears a benchmark, a missing key keeps it

    EXEC is only accepted from the dashboard ("source": "dashboard"); the
    other commands are accepted from any remote application.

    "OFF" is a standby mode: the device stays connected so it can hear TURN_ON,
    but stops sending telemetry and reports "STANDBY" in its heartbeat.
    The power state is saved to flash, so it survives reboots and power loss.

    The MQTT callback only queues messages; process() handles them from the
    main loop, so acks are never published from inside umqtt's callback.
    """

    def __init__(self, mqtt, leds=None):
        self.mqtt = mqtt
        self.leds = leds
        self.queue = []
        self.recent_ids = []
        self.led = Pin(POWER_LED_PIN, Pin.OUT) if POWER_LED_PIN is not None else None
        self.power_on = self._load_power()
        self._apply_led()
        self.last_restart_id = self._load_restart_id()
        print("Power state:", "ON" if self.power_on else "OFF (standby)")

    # ---------------------------------------------------------------- power

    def _load_power(self):

        try:
            with open(POWER_STATE_FILE) as file:
                return file.read().strip() != "OFF"

        except OSError:
            return True

    def _save_power(self):

        try:
            with open(POWER_STATE_FILE, "w") as file:
                file.write("ON" if self.power_on else "OFF")

        except OSError as error:
            print("Power state save error:", error)

    def _apply_led(self):

        if self.led is not None:
            self.led.value(1 if self.power_on else 0)

    def set_power(self, on):

        if on == self.power_on:
            return

        self.power_on = on
        self._apply_led()
        self._save_power()

        print("Power:", "ON" if on else "OFF (standby)")

    # -------------------------------------------------------------- restart

    def _load_restart_id(self):

        try:
            with open(RESTART_STATE_FILE) as file:
                return file.read().strip() or None

        except OSError:
            return None

    def _save_restart_id(self, request_id):

        try:
            with open(RESTART_STATE_FILE, "w") as file:
                file.write("" if request_id is None else str(request_id))

        except OSError as error:
            print("Restart state save error:", error)

    def _restart_is_replay(self, request_id):
        """True if this RESTART already rebooted the device once.

        Protects against a reboot loop when a RESTART was published with the
        retain flag (the broker re-sends it on every reconnect).
        """

        if request_id is not None:
            return str(request_id) == self.last_restart_id

        # No message_id to compare: ignore an id-less RESTART that arrives
        # right after a software reboot
        return (
            machine.reset_cause() == machine.SOFT_RESET
            and time.ticks_ms() < RESTART_GUARD_SECONDS * 1000
        )

    def restart(self, request_id=None, command="RESTART"):

        print("Restarting on remote command...")

        self._save_restart_id(request_id)
        self._ack(command, request_id, "SUCCESS")

        time.sleep_ms(500)

        # Clean disconnect publishes the retained OFFLINE status
        self.mqtt.disconnect()

        time.sleep_ms(200)

        machine.reset()

    # ------------------------------------------------------------- commands

    def on_message(self, topic, msg):
        """umqtt callback: queue only, handled later by process()."""

        if len(self.queue) < MAX_QUEUE:
            self.queue.append((topic, msg))
        else:
            print("Command queue full, dropped a message")

    def process(self):

        while self.queue:
            topic, msg = self.queue.pop(0)

            try:
                self._handle(topic, msg)

            except Exception as error:
                print("Command error:", error)

    def _handle(self, topic, msg):

        try:
            request = json.loads(msg)

        except ValueError:
            print("Ignored non-JSON command:", msg)
            return

        if not isinstance(request, dict):
            return

        if request.get("device_id") not in (None, DEVICE_ID):
            return

        # QoS 1 can deliver the same command twice: run it only once
        request_id = request.get("message_id")

        if request_id is not None:
            if request_id in self.recent_ids:
                print("Duplicate command ignored:", request_id)
                return

            self.recent_ids.append(request_id)
            self.recent_ids = self.recent_ids[-RECENT_IDS:]

        command = str(request.get("command", "")).upper()

        print("Command received:", command, "(id", str(request_id) + ")")

        if command == "EXEC":
            # Running code is only allowed from the dashboard
            if request.get("source") != "dashboard":
                self._ack(command, request_id, "REJECTED", "EXEC is only accepted from the dashboard")
                return

            remote_repl.handle(self.mqtt.client, DEVICE_ID, topic, msg)
            return

        if command in ("TURN_ON", "TURN_OFF"):
            self.set_power(command == "TURN_ON")
            self._ack(command, request_id, "SUCCESS")
            return

        if command in ("RESTART", "REBOOT"):
            if self._restart_is_replay(request_id):
                print("Ignored repeated RESTART (id", str(request_id) + ")")
                return

            self.restart(request_id, command)
            return

        if command == "LED" and self.leds is not None:
            index = self.leds.index_of(request.get("led"))
            state = str(request.get("state", "")).upper()

            if index < 0 or state not in ("ON", "OFF"):
                self._ack(command, request_id, "REJECTED", "Expected led red|green|blue|white and state ON|OFF", True)
            elif not self.leds.set_led(index, state == "ON"):
                self._ack(command, request_id, "REJECTED", "LEDs are in AUTO or SENSOR mode; switch the mode off first", True)
            else:
                self._ack(command, request_id, "SUCCESS", None, True)
            return

        if command == "SET_MODE" and self.leds is not None:
            if not self.leds.set_mode(request.get("mode")):
                self._ack(command, request_id, "REJECTED", "Expected mode MANUAL|AUTO|SENSOR", True)
            else:
                self._ack(command, request_id, "SUCCESS", None, True)
            return

        if command == "SET_BENCHMARKS" and self.leds is not None:
            values = []
            for key, current, low, high in (
                ("temperature", self.leds.bench_temp, -40, 80),
                ("humidity", self.leds.bench_hum, 0, 100),
            ):
                if key not in request:
                    values.append(current)
                elif request[key] is None:
                    values.append(None)
                elif isinstance(request[key], (int, float)) and low <= request[key] <= high:
                    values.append(round(float(request[key]), 1))
                else:
                    self._ack(command, request_id, "REJECTED", "temperature must be -40..80 and humidity 0..100 (or null)", True)
                    return
            self.leds.set_benchmarks(values[0], values[1])
            self._ack(command, request_id, "SUCCESS", None, True)
            return

        self._ack(command, request_id, "REJECTED", "Unknown command")

    def _ack(self, command, request_id, status, error=None, with_leds=False):

        payload = {
            "device_id": DEVICE_ID,
            "command": command,
            "status": status,
            "power": "ON" if self.power_on else "OFF",
            "request_id": request_id,
            "timestamp": time.time()
        }

        if error:
            payload["error"] = error

        if with_leds and self.leds is not None:
            payload.update(self.leds.describe())

        self.mqtt.publish(MQTT_ACK_TOPIC, payload, qos=1)
