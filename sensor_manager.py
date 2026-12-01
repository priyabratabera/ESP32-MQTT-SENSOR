import dht
from machine import Pin

from config import (
    SENSOR_PIN,
    SENSOR_TYPE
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

    def read_data(self):

        try:
            self.sensor.measure()

            temperature = self.sensor.temperature()
            humidity = self.sensor.humidity()

            if not self.validate_data(
                temperature, humidity
            ):
                print("Invalid sensor data")
                return None

            return {
                "temperature": temperature,
                "humidity": humidity
            }

        except OSError as error:

            print("Sensor error:", error)

            return None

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