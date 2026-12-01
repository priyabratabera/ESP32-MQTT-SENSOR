import network
import time

SSID = ""
PASSWORD = ""

wifi = network.WLAN(network.STA_IF)

# Reset Wi-Fi interface
wifi.active(False)
time.sleep(2)

# Enable Wi-Fi interface
wifi.active(True)
time.sleep(2)

print("Wi-Fi interface activated")

try:
    print("Connecting to Wi-Fi...")
    wifi.connect(SSID, PASSWORD)

    timeout = 30

    while not wifi.isconnected() and timeout > 0:
        print("Waiting... Status:", wifi.status())
        time.sleep(1)
        timeout -= 1

    if wifi.isconnected():
        print("Wi-Fi connected successfully!")
        print("Network configuration:", wifi.ifconfig())
        print("IP Address:", wifi.ifconfig()[0])
    else:
        print("Wi-Fi connection failed")
        print("Status:", wifi.status())

except OSError as error:
    print("Wi-Fi error:", error)