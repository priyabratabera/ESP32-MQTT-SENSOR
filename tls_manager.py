import ssl
import ntptime

from config import MQTT_CA_CERT


class TLSManager:

    def __init__(self):
        self.time_synced = False
        self.context = None

    def sync_time(self):

        if self.time_synced:
            return True

        try:
            print("Synchronizing time...")

            ntptime.settime()

            self.time_synced = True

            print("Time synchronized")

            return True

        except Exception as error:
            print("NTP error:", error)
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