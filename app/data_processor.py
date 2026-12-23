import json
from models import SensorData


ENERGY_PRICE_PER_KWH = 8.0
EMPTY_ROOM_POWER_LIMIT = 300.0
MIN_TEMPERATURE = 18.0
MAX_TEMPERATURE = 26.0
MEASUREMENT_INTERVAL = 5       # za prvoto merenje ili posle prekin
MAX_MEASUREMENT_GAP = 30       # podolga pauza (sekundi) = senzorot bil isklucen

# Prostorii kade opremata raboti i koga nema nikogo
ALWAYS_ON_ROOMS = {"SERVER"}

# Vreme na poslednoto merenje za sekoja prostorija
_last_timestamps = {}


def get_interval_seconds(sensor: SensorData) -> float:
    # Sobite prakaat na razlicno vreme (A na 5 s, drugite na 10 s),
    # zatoa se meri vistinskoto vreme od prethodnoto merenje.
    key = (sensor.device_id, sensor.room_id)
    previous = _last_timestamps.get(key)
    _last_timestamps[key] = sensor.timestamp

    if previous is None:
        return MEASUREMENT_INTERVAL

    elapsed = (sensor.timestamp - previous).total_seconds()

    if elapsed < 0 or elapsed > MAX_MEASUREMENT_GAP:
        return MEASUREMENT_INTERVAL

    return elapsed


def process_sensor_data(sensor: SensorData) -> dict:
    energy_kwh = (sensor.power_w / 1000) * (
        get_interval_seconds(sensor) / 3600)

    energy_cost = energy_kwh * ENERGY_PRICE_PER_KWH
    energy_waste = (
        not sensor.occupancy
        and sensor.power_w > EMPTY_ROOM_POWER_LIMIT
        and sensor.room_id not in ALWAYS_ON_ROOMS
    )

    alerts = []
    if energy_waste:
        alerts.append("Unnecessary energy consumption")

    if sensor.temperature > MAX_TEMPERATURE:
        alerts.append("High room temperature")

    elif sensor.temperature < MIN_TEMPERATURE:
        alerts.append("Low room temperature")

    processed_data = sensor.model_dump(mode="json")
    processed_data.update({
        "energy_kwh": round(energy_kwh, 6),
        "energy_cost_mkd": round(energy_cost, 6),
        "energy_waste": energy_waste,
        "alerts": alerts
    })

    return processed_data


if __name__ == "__main__":

    test_data = {
        "device_id": "sensor_01",
        "room_id": "A101",
        "temperature": 28.5,
        "humidity": 45,
        "occupancy": False,
        "power_w": 1200,
        "timestamp": "2026-11-19T17:30:00+00:00"
    }

    sensor = SensorData(**test_data)
    result = process_sensor_data(sensor)

    print("Processed sensor data:")
    print(json.dumps(result, indent=4))