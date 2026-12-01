from datetime import datetime, timezone


def adapt_sensor_data(raw_data: dict) -> dict:

    if not isinstance(raw_data, dict):
        raise ValueError("Sensor data must be a dictionary")

    adapted_data = {
        "device_id": raw_data.get("device_id",
                                  raw_data.get("sensor_id")),

        "room_id": raw_data.get("room_id",
                                raw_data.get("room")),

        "temperature": raw_data.get("temperature",
                                    raw_data.get("temp")),

        "humidity": raw_data.get("humidity",
                                 raw_data.get("hum")),

        "occupancy": raw_data.get("occupancy",
                                  raw_data.get("presence")),

        "power_w": raw_data.get("power_w",
                                raw_data.get("power")),

        "timestamp": raw_data.get("timestamp") or datetime.now(timezone.utc).isoformat()

    }

    return adapted_data



if __name__ == "__main__":
    import json

    raw_data = {
        "sensor_id": "sensor_01",
        "room": "A101",
        "temp": 24.5,
        "hum": 45,
        "presence": True,
        "power": 850,
        "timestamp": "2026-11-19T17:30:00+00:00"
    }

    adapted_data = adapt_sensor_data(raw_data)

    print("Original data:")
    print(json.dumps(raw_data, indent=4))

    print("\nAdapted data:")
    print(json.dumps(adapted_data, indent=4))
