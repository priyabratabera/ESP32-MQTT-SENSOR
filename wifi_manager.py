import network
import time

from config import WIFI_PASSWORD, WIFI_SSID, WIFI_TIMEOUT


class WiFiManager:

    def __init__(self):
        self.wifi = network.WLAN(network.STA_IF)

    def is_connected(self):
        return self.wifi.isconnected()

    def connect(self):

        if self.is_connected():
            return True

        print("Connecting to Wi-Fi...")

        try:
            # Reset Wi-Fi interface
            self.wifi.active(False)
            time.sleep(2)

            self.wifi.active(True)
            time.sleep(2)

            self.wifi.connect(
                WIFI_SSID,
                WIFI_PASSWORD
            )

            start_time = time.ticks_ms()

            while not self.is_connected():

                elapsed = time.ticks_diff(
                    time.ticks_ms(),
                    start_time
                )

                if elapsed >= WIFI_TIMEOUT * 1000:
                    print("Wi-Fi connection timeout")
                    self.wifi.active(False)
                    return False

                time.sleep(1)

            print("Wi-Fi connected successfully!")
            print("IP Address:", self.get_ip())

            return True

        except OSError as error:

            print("Wi-Fi error:", error)

            return False

    def get_ip(self):

        if self.is_connected():
            return self.wifi.ifconfig()[0]

        return None

    def get_signal_strength(self):

        if self.is_connected():
            return self.wifi.status("rssi")

        return None

    def ensure_connection(self):

        if self.is_connected():
            return True

        print("Wi-Fi disconnected.")
        print("Attempting reconnection...")

        return self.connect()