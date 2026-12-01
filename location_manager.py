import gc
import time

try:
    import requests
except ImportError:
    import urequests as requests

from config import (
    LOCATION_LOOKUP_URL,
    LOCATION_REFRESH_INTERVAL,
    LOCATION_RETRY_INTERVAL,
    LOCATION_TIMEOUT
)


class LocationManager:
    """Looks up city / region / country / ISP / public IP from LOCATION_LOOKUP_URL.

    The result is cached and the URL is only called:
      - right after the device comes (back) online -> refresh_now()
      - every LOCATION_REFRESH_INTERVAL seconds while it stays online
      - every LOCATION_RETRY_INTERVAL seconds while lookups are failing
    """

    def __init__(self):
        self.location = None
        self.isp_info = {}
        self.last_attempt = None
        self.last_success = None

    def refresh_now(self):
        """Force a lookup on the next update() (call after reconnecting)."""

        self.last_attempt = None
        self.last_success = None

    def _due(self):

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

    def update(self):

        if not self._due():
            return

        self.last_attempt = time.ticks_ms()

        response = None

        try:
            gc.collect()

            response = requests.get(LOCATION_LOOKUP_URL, timeout=LOCATION_TIMEOUT)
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
