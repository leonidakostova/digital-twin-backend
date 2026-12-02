
import json
import sqlite3
import paho.mqtt.client as mqtt
from config import BROKER_HOST, BROKER_PORT, TELEMETRY_TOPIC

from pydantic import ValidationError
from data_adapter import adapt_sensor_data
from models import SensorData
from data_processor import process_sensor_data
from database import init_database, save_sensor_data

#
# BROKER_HOST = "broker.hivemq.com"
# BROKER_PORT = 1883
# TOPIC = "finki-digitalen-bliznak-2026/faculty/room/+/telemetry"


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print(f"Successfully connected to MQTT Broker: {BROKER_HOST}")
        client.subscribe(TELEMETRY_TOPIC, qos=1)
        print(f"Subscribed to: {TELEMETRY_TOPIC}")

    else:
        print(f"Connection failed: {reason_code}")


def on_message(client, userdata, message):
    try:
        payload = message.payload.decode("utf-8")
        raw_data = json.loads(payload)

        #adapted_data = adapt_sensor_data(raw_data)
        adapted_data = adapt_sensor_data(raw_data, message.topic)

        validated_data = SensorData(**adapted_data)

        processed_data = process_sensor_data(validated_data)

        save_sensor_data(processed_data)

        print("\nNew processed sensor data received!")
        print(f"Topic: {message.topic}")
        print(json.dumps(processed_data, indent=4))
        print("-" * 50)

    except json.JSONDecodeError:
        print("ERROR: Invalid JSON message")

    except ValidationError as error:
        print("ERROR: Sensor data validation failed")
        print(error)

    except ValueError as error:
        print(f"ERROR: {error}")

    except sqlite3.Error as error:
        print(f"DATABASE ERROR: {error}")


    except Exception as error:
        # Bez ova, edna neocekuvana greska go gasi celiot subscriber
        print(f"UNEXPECTED ERROR: {type(error).__name__}: {error}")

def start_mqtt():
    init_database()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(BROKER_HOST, BROKER_PORT, 60)
    client.loop_forever()


if __name__ == "__main__":
    start_mqtt()
