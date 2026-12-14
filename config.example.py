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
MQTT_HEARTBEAT_INTERVAL = 1  # the dashboard shows OFFLINE after ~2 s of silence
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

MQTT_KEEPALIVE = 5  # broker publishes OFFLINE (LWT) after ~1.5x this with no traffic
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
LOCATION_REFRESH_INTERVAL = 900  # 15 minutes while online
LOCATION_RETRY_INTERVAL = 60
LOCATION_TIMEOUT = 3  # keep well below MQTT_KEEPALIVE so the loop never stalls

# NTP time sync (needed before TLS). Tried in order until one answers.
NTP_SERVERS = ("time.google.com", "time.cloudflare.com", "in.pool.ntp.org", "pool.ntp.org")
NTP_TIMEOUT = 3

# Message ID persistence (survives power loss). Saved to flash once per
# block of MESSAGE_ID_SAVE_EVERY messages to limit flash wear.
MESSAGE_ID_FILE = "/message_id.txt"
MESSAGE_ID_SAVE_EVERY = 100

# Dashboard on/off button: OFF = standby (no telemetry, heartbeat "STANDBY").
# State is saved to flash so it survives reboots. LED shows the state
# (GPIO 2 = on-board LED on most ESP32 dev boards; None to disable).
POWER_STATE_FILE = "/power_state.txt"
POWER_LED_PIN = 2

# The four LEDs switched from the dashboard, in order: red, green, blue, white.
# Also the AUTO-mode chase order (one LED at a time, LED_CHASE_STEP_MS each).
# All LEDs are off after boot (MANUAL mode). See led_controller.py.
LED_PINS = (5, 18, 19, 22)
LED_CHASE_STEP_MS = 1000

# Sensor faults: one retry per reading, and failures are published to
# MQTT_ERROR_TOPIC (first failure, then at most once per interval).
SENSOR_RETRY_DELAY_MS = 2200  # DHT sensors need ~2 s between reads
SENSOR_ERROR_REPORT_INTERVAL = 60

# RESTART / REBOOT command: the last restart's message_id is saved so a
# retained RESTART can't cause a reboot loop.
RESTART_STATE_FILE = "/restart_id.txt"
RESTART_GUARD_SECONDS = 60
