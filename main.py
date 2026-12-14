import time

from wifi_manager import WiFiManager
from sensor_manager import SensorManager
from mqtt_manager import MQTTManager
from location_manager import LocationManager
from command_handler import CommandHandler
from led_controller import LedController
import remote_repl

from config import (
    DEVICE_ID,
    SENSOR_TYPE,
    SENSOR_READ_INTERVAL,
    MQTT_TELEMETRY_TOPIC,
    MQTT_HEARTBEAT_TOPIC,
    MQTT_HEARTBEAT_INTERVAL,
    MQTT_RETRY_DELAY,
    MQTT_COMMAND_CHECK_INTERVAL_MS,
    MQTT_ERROR_TOPIC,
    SENSOR_PIN,
    SENSOR_ERROR_REPORT_INTERVAL
)


wifi = WiFiManager()
sensor = SensorManager()
mqtt = MQTTManager()
location = LocationManager()
leds = LedController()  # all LEDs off, MANUAL mode
commands = CommandHandler(mqtt, leds)

mqtt.set_message_handler(commands.on_message)

# Objects available in the dashboard's Device console (over Wi-Fi),
# e.g. sensor.read_data(), wifi.get_ip(), commands.power_on
remote_repl._ns.update({
    "wifi": wifi,
    "sensor": sensor,
    "mqtt": mqtt,
    "location": location,
    "commands": commands,
    "leds": leds
})

last_sensor_read = time.ticks_ms()
last_heartbeat = time.ticks_ms()

# Sensor fault reporting on MQTT_ERROR_TOPIC
sensor_failures = 0          # consecutive failed readings
last_error_report = None     # ticks_ms of the last error message


def report_sensor_error(error):
    """Publish a sensor fault: on the first failure, then at most every
    SENSOR_ERROR_REPORT_INTERVAL seconds while it keeps failing."""

    global last_error_report

    now = time.ticks_ms()

    if last_error_report is not None and time.ticks_diff(
        now, last_error_report
    ) < SENSOR_ERROR_REPORT_INTERVAL * 1000:
        return

    code, detail = error

    if mqtt.publish(
        MQTT_ERROR_TOPIC,
        {
            "device_id": DEVICE_ID,
            "error": code,
            "sensor": SENSOR_TYPE,
            "pin": SENSOR_PIN,
            "detail": detail,
            "failures": sensor_failures,
            "timestamp": time.time()
        },
        qos=1
    ):
        last_error_report = now


def report_sensor_recovered():

    global last_error_report

    mqtt.publish(
        MQTT_ERROR_TOPIC,
        {
            "device_id": DEVICE_ID,
            "event": "SENSOR_RECOVERED",
            "sensor": SENSOR_TYPE,
            "pin": SENSOR_PIN,
            "failures": sensor_failures,
            "timestamp": time.time()
        },
        qos=1
    )

    last_error_report = None

print("SmartSense IoT started")

time.sleep(3)

try:

    while True:

        # Ensure Wi-Fi connectivity
        if not wifi.ensure_connection():

            mqtt.close()

            time.sleep(MQTT_RETRY_DELAY)

            continue

        # Ensure MQTT connectivity
        was_online = mqtt.connected

        if not mqtt.ensure_connection():

            time.sleep(MQTT_RETRY_DELAY)

            continue

        # Device just came (back) online -> fetch location again
        if not was_online:
            location.refresh_now()

        # Location lookup: cached, URL only called when due
        location.update()

        # Dashboard commands: TURN_ON / TURN_OFF / EXEC
        if not mqtt.check_messages():
            continue

        commands.process()

        if not mqtt.connected:
            continue

        now = time.ticks_ms()

        # Sensor telemetry (paused while switched OFF / standby)
        if commands.power_on and time.ticks_diff(
            now,
            last_sensor_read
        ) >= SENSOR_READ_INTERVAL * 1000:

            last_sensor_read = now

            try:

                data = sensor.read_data()

                if data is None:
                    sensor_failures += 1

                    if sensor.last_error is not None:
                        report_sensor_error(sensor.last_error)

                else:
                    if sensor_failures:
                        report_sensor_recovered()

                    sensor_failures = 0

                    # SENSOR LED mode compares the reading with the benchmarks
                    leds.on_reading(data["temperature"], data["humidity"])

                    location_info = dict(location.get_location() or {})
                    location_info["local_ip"] = wifi.get_ip()

                    payload = {
                        "device_id": DEVICE_ID,
                        "sensor_type": SENSOR_TYPE,
                        "temperature": data["temperature"],
                        "humidity": data["humidity"],
                        "wifi_connected": True,
                        "rssi": wifi.get_signal_strength(),
                        "location": location_info,
                        "timestamp": time.time()
                    }

                    if mqtt.publish(
                        MQTT_TELEMETRY_TOPIC,
                        payload,
                        qos=1
                    ):
                        print("Telemetry:", payload)

            except Exception as error:
                print("Sensor error:", error)

        # Device heartbeat
        if time.ticks_diff(
            now,
            last_heartbeat
        ) >= MQTT_HEARTBEAT_INTERVAL * 1000:

            last_heartbeat = now

            heartbeat = {
                "device_id": DEVICE_ID,
                "status": "ONLINE" if commands.power_on else "STANDBY",
                "timestamp": time.time()
            }
            # "mode" + "leds", so the dashboard shows the real switch states
            heartbeat.update(leds.describe())

            mqtt.publish(MQTT_HEARTBEAT_TOPIC, heartbeat, qos=1)

        # Short delay to reduce CPU usage (also how often commands are checked)
        time.sleep_ms(MQTT_COMMAND_CHECK_INTERVAL_MS)

finally:
    mqtt.disconnect()