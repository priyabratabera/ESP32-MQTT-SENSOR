import time

import dht
from machine import Pin

from config import (
    SENSOR_PIN,
    SENSOR_TYPE,
    SENSOR_RETRY_DELAY_MS
)


class SensorManager:

    def __init__(self):

        if SENSOR_TYPE == "DHT11":
            self.sensor = dht.DHT11(
                Pin(SENSOR_PIN)
            )

        elif SENSOR_TYPE == "DHT22":
            self.sensor = dht.DHT22(
                Pin(SENSOR_PIN)
            )

        else:
            raise ValueError(
                "Unsupported sensor type"
            )

        # Why the last read_data() returned None: (code, detail)
        self.last_error = None

    def _read_once(self):

        try:
            self.sensor.measure()

            temperature = self.sensor.temperature()
            humidity = self.sensor.humidity()

        except OSError as error:
            code = "SENSOR_TIMEOUT" if "ETIMEDOUT" in str(error) else "SENSOR_READ_ERROR"
            return None, (code, str(error))

        if not self.validate_data(temperature, humidity):
            detail = "temperature={} humidity={}".format(temperature, humidity)
            return None, ("SENSOR_INVALID_DATA", detail)

        return {
            "temperature": temperature,
            "humidity": humidity
        }, None

    def read_data(self):
        """Read the sensor, retrying once. None on failure (see last_error)."""

        data, error = self._read_once()

        if error is not None:
            print("Sensor error:", error[1], "- retrying")

            # DHT sensors need ~2 s between reads
            time.sleep_ms(SENSOR_RETRY_DELAY_MS)

            data, error = self._read_once()

            if error is not None:
                print("Sensor error:", error[1])

        self.last_error = error

        return data

    def validate_data(self, temperature, humidity):

        if SENSOR_TYPE == "DHT11":
            if not 0 <= temperature <= 50:
                return False

        elif SENSOR_TYPE == "DHT22":
            if not -40 <= temperature <= 80:
                return False

        if not 0 <= humidity <= 100:
            return False

        return True
