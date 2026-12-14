import json

from umqtt.simple import MQTTClient
from tls_manager import TLSManager
from message_counter import MessageCounter

from config import (
    DEVICE_ID,
    MQTT_BROKER,
    MQTT_PORT,
    MQTT_CLIENT_ID,
    MQTT_USERNAME,
    MQTT_PASSWORD,
    MQTT_KEEPALIVE,
    MQTT_STATUS_TOPIC,
    MQTT_COMMAND_TOPIC
)


class MQTTManager:

    def __init__(self):
        self.client = None
        self.connected = False
        self.tls = TLSManager()
        self.message_counter = MessageCounter()
        self.message_handler = None

    def connect(self):

        self.close()

        try:
            if not self.tls.sync_time():
                return False

            context = self.tls.create_context()

            self.client = MQTTClient(
                client_id=MQTT_CLIENT_ID.encode(),
                server=MQTT_BROKER,
                port=MQTT_PORT,
                user=MQTT_USERNAME.encode(),
                password=MQTT_PASSWORD.encode(),
                keepalive=MQTT_KEEPALIVE,
                ssl=context
            )

            # Last Will and Testament
            offline_payload = json.dumps({
                "device_id": DEVICE_ID,
                "status": "OFFLINE"
            })

            self.client.set_last_will(
                MQTT_STATUS_TOPIC.encode(),
                offline_payload.encode(),
                retain=True,
                qos=1
            )

            print("Connecting to Oracle Cloud...")

            self.client.connect()

            self.connected = True

            print("Oracle MQTT connected")

            # Commands from the dashboard (re-subscribed on every reconnect)
            if self.message_handler is not None:
                self.client.set_callback(self.message_handler)

                if not self.subscribe(MQTT_COMMAND_TOPIC, qos=1):
                    return False

                print("Subscribed to", MQTT_COMMAND_TOPIC)

            return self.publish(
                MQTT_STATUS_TOPIC,
                {
                    "device_id": DEVICE_ID,
                    "status": "ONLINE"
                },
                qos=1,
                retain=True
            )

        except Exception as error:

            print("MQTT connection error:", error)

            self.close()

            return False

    def ensure_connection(self):

        if self.connected:
            return True

        return self.connect()

    def publish(
        self,
        topic,
        message,
        qos=0,
        retain=False
    ):

        if not self.connected:
            return False

        try:
            if isinstance(message, dict):
                message["message_id"] = self.message_counter.next()
                message = json.dumps(message)

            if isinstance(message, str):
                message = message.encode()

            if isinstance(topic, str):
                topic = topic.encode()

            self.client.publish(
                topic,
                message,
                qos=qos,
                retain=retain
            )

            return True

        except Exception as error:

            print("Publish error:", error)

            self.close()

            return False

    def subscribe(self, topic, qos=1):

        if not self.connected:
            return False

        try:
            self.client.subscribe(
                topic.encode(),
                qos=qos
            )

            return True

        except Exception as error:

            print("Subscribe error:", error)

            self.close()

            return False

    def set_message_handler(self, handler):
        """handler(topic, msg) for messages on MQTT_COMMAND_TOPIC."""

        self.message_handler = handler

        if self.client:
            self.client.set_callback(handler)

    def check_messages(self):

        if not self.connected:
            return False

        try:
            self.client.check_msg()

            return True

        except Exception as error:

            print("MQTT check error:", error)

            self.close()

            return False

    def close(self):

        if self.client:

            try:
                self.client.sock.close()

            except Exception:
                pass

        self.client = None
        self.connected = False

    def disconnect(self):

        if self.connected:

            self.publish(
                MQTT_STATUS_TOPIC,
                {
                    "device_id": DEVICE_ID,
                    "status": "OFFLINE"
                },
                qos=1,
                retain=True
            )

            if self.client:
                try:
                    self.client.disconnect()
                except Exception:
                    pass

        self.close()