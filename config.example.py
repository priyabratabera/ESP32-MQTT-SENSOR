# Copy this file to config.py and fill in your own values.
# config.py is git-ignored so your credentials stay local.

WIFI_SSID = "your-wifi-ssid"
WIFI_PASSWORD = "your-wifi-password"

WIFI_TIMEOUT = 20
WIFI_CHECK_INTERVAL = 5
WIFI_RETRY_DELAY = 5

# Device configuration
DEVICE_ID = "ESP32-001"

# Sensor configuration
SENSOR_PIN = 4
SENSOR_READ_INTERVAL = 2
SENSOR_TYPE = "DHT22"
# MQTT Configuration

MQTT_BROKER = "your-mqtt-broker-host"
MQTT_PORT = 8883
MQTT_HEARTBEAT_INTERVAL = 30
# Incoming command checking
MQTT_COMMAND_CHECK_INTERVAL_MS = 50

# Local (non-TLS) broker example:
#MQTT_BROKER = "192.168.x.x"
#MQTT_PORT = 1883

MQTT_CLIENT_ID = DEVICE_ID

MQTT_USERNAME = "your-mqtt-username"
MQTT_PASSWORD = "your-mqtt-password"
MQTT_SSL = True
MQTT_CA_CERT = "/mqtt-ca.der"

MQTT_KEEPALIVE = 60
MQTT_RETRY_DELAY = 5
MQTT_SOCKET_TIMEOUT = 5
SENSOR_READ_INTERVAL = 5

# MQTT Topics

MQTT_BASE_TOPIC = "smartsense/" + DEVICE_ID

MQTT_TELEMETRY_TOPIC = MQTT_BASE_TOPIC + "/telemetry"
MQTT_STATUS_TOPIC = MQTT_BASE_TOPIC + "/status"
MQTT_HEARTBEAT_TOPIC = MQTT_BASE_TOPIC + "/heartbeat"
MQTT_COMMAND_TOPIC = MQTT_BASE_TOPIC + "/commands"
MQTT_ACK_TOPIC = MQTT_BASE_TOPIC + "/ack"
MQTT_ERROR_TOPIC = MQTT_BASE_TOPIC + "/errors"

# Location / ISP lookup (IP geolocation, free tier: HTTP only, 45 req/min)
LOCATION_LOOKUP_URL = "http://ip-api.com/json/?fields=status,message,country,regionName,city,isp,query"
LOCATION_REFRESH_INTERVAL = 3600
LOCATION_RETRY_INTERVAL = 60
