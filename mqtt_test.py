import time

from umqtt.simple import MQTTClient
from wifi_manager import WiFiManager

from config import (
    MQTT_BROKER,
    MQTT_PORT,
    MQTT_CLIENT_ID,
    MQTT_USERNAME,
    MQTT_PASSWORD,
    MQTT_KEEPALIVE,
    MQTT_BASE_TOPIC
)

wifi = WiFiManager()

while not wifi.ensure_connection():
    time.sleep(5)

client = MQTTClient(
    client_id=MQTT_CLIENT_ID.encode(),
    server=MQTT_BROKER,
    port=MQTT_PORT,
    user=MQTT_USERNAME.encode(),
    password=MQTT_PASSWORD.encode(),
    keepalive=MQTT_KEEPALIVE
)

print("Connecting to MQTT broker...")

client.connect()

print("MQTT connected successfully")

try:
    while True:

        client.publish(
            (MQTT_BASE_TOPIC + "/test").encode(),
            b"Hello This is Test Message from ESP32",
            qos=1
        )

        print("Message published successfully")

        time.sleep(5)

finally:
    client.disconnect()