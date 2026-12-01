import network
import time
import ubinascii

from config import WIFI_PASSWORD, WIFI_SSID, WIFI_TIMEOUT


class WiFiManager:

    def __init__(self):
        self.wifi = network.WLAN(network.STA_IF)
        self._network_cache = None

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

    def _scan_access_point(self, ssid):
        """Find the connected AP in a scan to get its BSSID and security."""

        auth_modes = {
            0: "OPEN",
            1: "WEP",
            2: "WPA-PSK",
            3: "WPA2-PSK",
            4: "WPA/WPA2-PSK",
            5: "WPA2-ENTERPRISE",
            6: "WPA3-PSK",
            7: "WPA2/WPA3-PSK"
        }

        try:
            channel = self.wifi.config("channel")
            best = None

            for ap in self.wifi.scan():
                if ap[0].decode() != ssid:
                    continue

                # Prefer the AP on our channel, then the strongest one
                if best is None or (
                    (ap[2] == channel, ap[3])
                    > (best[2] == channel, best[3])
                ):
                    best = ap

            if best is None:
                return {}

            return {
                "bssid": ubinascii.hexlify(best[1], ":").decode(),
                "security": auth_modes.get(best[4], str(best[4]))
            }

        except Exception as error:
            print("Wi-Fi scan error:", error)
            return {}

    def get_network_info(self):
        """Details read from the Wi-Fi connection itself (no internet)."""

        if not self.is_connected():
            return None

        ip, subnet, gateway, dns = self.wifi.ifconfig()

        # Static details: re-read only when the IP changes (new connection)
        if self._network_cache is None or self._network_cache["local_ip"] != ip:

            ssid = self.wifi.config("ssid")

            info = {
                "ssid": ssid,
                "channel": self.wifi.config("channel"),
                "local_ip": ip,
                "subnet": subnet,
                "gateway": gateway,
                "dns": dns,
                "mac": ubinascii.hexlify(
                    self.wifi.config("mac"), ":"
                ).decode(),
                "hostname": network.hostname()
            }

            info.update(self._scan_access_point(ssid))

            self._network_cache = info

            print("Network info:", info)

        return self._network_cache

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