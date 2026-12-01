import gc
import time

try:
    import requests
except ImportError:
    import urequests as requests

from config import (
    LOCATION_LOOKUP_URL,
    LOCATION_REFRESH_INTERVAL,
    LOCATION_RETRY_INTERVAL
)


class LocationManager:
    """Looks up city / region / country / ISP / public IP from LOCATION_LOOKUP_URL.

    The result is cached and refreshed every LOCATION_REFRESH_INTERVAL
    seconds, or immediately when the local IP changes (e.g. Wi-Fi
    reconnect). A failed lookup is retried after LOCATION_RETRY_INTERVAL.
    """

    def __init__(self):
        self.location = None
        self.isp_info = {}
        self.last_local_ip = None
        self.last_attempt = None
        self.last_success = None

    def _due(self, local_ip):

        if local_ip != self.last_local_ip:
            return True

        now = time.ticks_ms()

        if self.last_success is None:
            return (
                self.last_attempt is None
                or time.ticks_diff(now, self.last_attempt)
                >= LOCATION_RETRY_INTERVAL * 1000
            )

        return (
            time.ticks_diff(now, self.last_success)
            >= LOCATION_REFRESH_INTERVAL * 1000
        )

    def update(self, local_ip):

        if local_ip is None or not self._due(local_ip):
            return

        if local_ip != self.last_local_ip:
            self.last_success = None

        self.last_local_ip = local_ip
        self.last_attempt = time.ticks_ms()

        response = None

        try:
            gc.collect()

            response = requests.get(LOCATION_LOOKUP_URL, timeout=10)
            data = response.json()

            if data.get("status") != "success":
                print("Location lookup failed:", data.get("message"))
                return

            self.location = {
                "city": data.get("city"),
                "region": data.get("regionName"),
                "country": data.get("country")
            }

            self.isp_info = {
                "isp": data.get("isp"),
                "public_ip": data.get("query")
            }

            self.last_success = self.last_attempt

            print("Location:", self.location, self.isp_info)

        except Exception as error:
            print("Location lookup error:", error)

        finally:
            if response is not None:
                try:
                    response.close()
                except Exception:
                    pass

            gc.collect()

    def get_location(self):
        return self.location

    def get_isp_info(self):
        return self.isp_info
