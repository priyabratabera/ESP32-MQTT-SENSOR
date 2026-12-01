import time
import ssl
import ntptime
import json

from umqtt.simple import MQTTClient
from wifi_manager import WiFiManager

from config import (
    MQTT_BROKER,
    MQTT_PORT,
    MQTT_USERNAME,
    MQTT_PASSWORD,
    MQTT_CA_CERT
)

# Connect Wi-Fi
wifi = WiFiManager()

if not wifi.ensure_connection():
    raise RuntimeError("Wi-Fi connection failed")

print("Wi-Fi connected")

# Synchronize device clock
print("Synchronizing time...")
ntptime.settime()

print("Time synchronized:", time.gmtime())

# Create SSL context
context = ssl.SSLContext(
    ssl.PROTOCOL_TLS_CLIENT
)

context.verify_mode = ssl.CERT_REQUIRED

with open(MQTT_CA_CERT, "rb") as file:
    context.load_verify_locations(
        cadata=file.read()
    )

print("SSL certificate loaded")

# Initialize MQTT client
client = MQTTClient(
    client_id=b"ESP32-cloud-test",
    server=MQTT_BROKER,
    port=MQTT_PORT,
    user=MQTT_USERNAME.encode(),
    password=MQTT_PASSWORD.encode(),
    keepalive=60,
    ssl=context
)

print("Connecting to Oracle Cloud...")

client.connect()

print("Oracle Cloud MQTT connected")

# Publish test messages
try:
    while True:

        payload = {
            "device_id": "ESP32-001",
            "message": "Hello from ESP32",
            "server": "Oracle Cloud"
        }

        client.publish(
            b"smartsense/ESP32-001/test",
            json.dumps(payload).encode(),
            qos=1
        )

        print("Message published:", payload)

        time.sleep(2)

finally:
    client.disconnect()