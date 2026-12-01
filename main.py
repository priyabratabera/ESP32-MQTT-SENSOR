import time

from wifi_manager import WiFiManager
from sensor_manager import SensorManager
from mqtt_manager import MQTTManager

from config import (
    DEVICE_ID,
    SENSOR_TYPE,
    SENSOR_READ_INTERVAL,
    MQTT_TELEMETRY_TOPIC,
    MQTT_HEARTBEAT_TOPIC,
    MQTT_HEARTBEAT_INTERVAL,
    MQTT_RETRY_DELAY
)


wifi = WiFiManager()
sensor = SensorManager()
mqtt = MQTTManager()

last_sensor_read = time.ticks_ms()
last_heartbeat = time.ticks_ms()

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
        if not mqtt.ensure_connection():

            time.sleep(MQTT_RETRY_DELAY)

            continue

        now = time.ticks_ms()

        # Sensor telemetry
        if time.ticks_diff(
            now,
            last_sensor_read
        ) >= SENSOR_READ_INTERVAL * 1000:

            last_sensor_read = now

            try:

                data = sensor.read_data()

                if data is not None:

                    payload = {
                        "device_id": DEVICE_ID,
                        "sensor_type": SENSOR_TYPE,
                        "temperature": data["temperature"],
                        "humidity": data["humidity"],
                        "wifi_connected": True,
                        "rssi": wifi.get_signal_strength(),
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

            mqtt.publish(
                MQTT_HEARTBEAT_TOPIC,
                {
                    "device_id": DEVICE_ID,
                    "status": "ONLINE",
                    "timestamp": time.time()
                },
                qos=1
            )

        # Short delay to reduce CPU usage
        time.sleep_ms(50)

finally:
    mqtt.disconnect()