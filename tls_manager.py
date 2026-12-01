import ssl
import time

import ntptime

from config import MQTT_CA_CERT, NTP_SERVERS, NTP_TIMEOUT


class TLSManager:

    def __init__(self):
        self.time_synced = False
        self.context = None

    def sync_time(self):

        if self.time_synced:
            return True

        ntptime.timeout = NTP_TIMEOUT

        for host in NTP_SERVERS:
            try:
                print("Synchronizing time with", host, "...")

                ntptime.host = host
                ntptime.settime()

                self.time_synced = True

                print("Time synchronized:", time.gmtime())

                return True

            except Exception as error:
                print("NTP error (" + host + "):", error)

        # All servers failed. If the RTC already holds a valid time
        # (e.g. after a soft reset), it is good enough for TLS.
        if time.gmtime()[0] >= 2025:
            print("NTP unavailable, using existing RTC time:", time.gmtime())
            return True

        return False

    def create_context(self):

        if self.context is not None:
            return self.context

        context = ssl.SSLContext(
            ssl.PROTOCOL_TLS_CLIENT
        )

        context.verify_mode = ssl.CERT_REQUIRED

        with open(MQTT_CA_CERT, "rb") as file:
            context.load_verify_locations(
                cadata=file.read()
            )

        self.context = context

        print("TLS context initialized")

        return self.context