from datetime import datetime, timezone

def device_id_from_topic(topic: str | None) -> str | None:
    # smartclassroom/test/<MAC>/room/<ROOM>/telemetry -> <MAC>
    if not topic:
        return None
    parts = topic.split("/")
    if "room" in parts:
        index = parts.index("room")
        if index >= 1:
            return parts[index - 1]
    return None


def room_id_from_topic(topic: str | None) -> str | None:
    if not topic:
        return None
    parts = topic.split("/")
    if "room" in parts:
        index = parts.index("room")
        if index + 1 < len(parts):
            return parts[index + 1]
    return None


def adapt_sensor_data(raw_data: dict, topic: str | None = None) -> dict:

    if not isinstance(raw_data, dict):
        raise ValueError("Sensor data must be a dictionary")

    device_id = (raw_data.get("device_id")
                 or raw_data.get("sensor_id")
                 or device_id_from_topic(topic))

    room_id = (raw_data.get("room_id")
               or raw_data.get("room")
               or room_id_from_topic(topic))

    # Ako ESP32 nema NTP vreme, go stavame vremeto na primanje
    timestamp = (raw_data.get("timestamp")
                 or datetime.now(timezone.utc).isoformat())

    adapted_data = {
        "device_id": device_id,
        "room_id": room_id,
        "temperature": raw_data.get("temperature", raw_data.get("temp")),
        "humidity": raw_data.get("humidity", raw_data.get("hum")),
        "occupancy": raw_data.get("occupancy", raw_data.get("presence")),
        "power_w": raw_data.get("power_w", raw_data.get("power")),
        "timestamp": timestamp,

        # Dopolnitelni polinja od Wokwi
        "light": raw_data.get("light"),
        "motion": raw_data.get("motion"),
        "ventilation": raw_data.get("ventilation"),
        "heating": raw_data.get("heating"),
        "cooling": raw_data.get("cooling"),
        "lighting": raw_data.get("lighting"),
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
