import json
import random
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


BROKER_HOST = "broker.hivemq.com"
BROKER_PORT = 1883
DEVICE_ID = "simulator"
ROOM_ID = "A"
TOPIC = f"smartclassroom/test/{DEVICE_ID}/room/{ROOM_ID}/telemetry"
PUBLISH_INTERVAL = 5

# Ista simulirana potrosuvacka kako vo Wokwi
POWER = {"ventilation": 100, "heating": 2000, "cooling": 1500, "lighting": 200}


def generate_sensor_data():
    temperature = round(random.uniform(16, 30), 2)
    occupancy = random.choice([True, False])

    devices = {
        "ventilation": random.choice([True, False]),
        "heating": temperature < 18,
        "cooling": temperature > 26,
        "lighting": random.choice([True, False]),
    }

    power_w = sum(POWER[name] for name, on in devices.items() if on)

    return {
        "room_id": ROOM_ID,
        "temperature": temperature,
        "humidity": round(random.uniform(35, 65), 2),
        "light": round(random.uniform(0, 800), 1),
        "motion": occupancy,
        "occupancy": occupancy,
        **devices,
        "power_w": power_w,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    }


def main():

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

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
