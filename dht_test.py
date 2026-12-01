import dht
from machine import Pin
import time

sensor = dht.DHT22(Pin(4))

time.sleep(2)

while True:
    try:
        sensor.measure()

        temperature = sensor.temperature()
        humidity = sensor.humidity()

        print("-------------------------")
        print("Temperature:", temperature, "°C")
        print("Humidity:", humidity, "%")
        print("-------------------------")

    except OSError as error:
        print("Sensor reading failed:", error)

    time.sleep(5)