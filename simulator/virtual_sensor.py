import json
import random
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


BROKER_HOST = "broker.hivemq.com"
BROKER_PORT = 1883
TOPIC = "finki-digitalen-bliznak-2026/faculty/room/A101/telemetry"



DEVICE_ID = "sensor_01"
ROOM_ID = "A101"
PUBLISH_INTERVAL = 10


def generate_sensor_data():
    return {
        "device_id": DEVICE_ID,
        "room_id": ROOM_ID,
        "temperature": round(random.uniform(20, 28), 2),
        "humidity": round(random.uniform(35, 65), 2),
        "occupancy": random.choice([True, False]),
        "power_w": round(random.uniform(200, 1500), 2),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id="virtual_sensor_01")

    client.connect(BROKER_HOST, BROKER_PORT, 60)
    client.loop_start()

    print("Virtual sensor started!")
    print("MQTT Broker:", BROKER_HOST)
    print("Topic:", TOPIC)
    print("-" * 50)

    try:
        while True:
            sensor_data = generate_sensor_data()

            payload = json.dumps(sensor_data)

            try:
                result = client.publish(TOPIC, payload, qos=1)
                result.wait_for_publish(timeout=5)

                if result.is_published():
                    print("Published:", payload)
                else:
                    print("Message not confirmed")
            except RuntimeError as error:
                print("Connection lost, retrying:", error)

            time.sleep(PUBLISH_INTERVAL)

    except KeyboardInterrupt:
        print("\nVirtual sensor stopped.")

    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
