

from pydantic import BaseModel, Field, AwareDatetime


class SensorData(BaseModel):
    device_id: str = Field(min_length=1)
    room_id: str = Field(min_length=1)

    temperature: float = Field(ge=-40, le=85)
    humidity: float = Field(ge=0, le=100)

    occupancy: bool = Field(strict=True)

    power_w: float = Field(ge=0)

    timestamp: AwareDatetime


    # Dopolnitelni podatoci od Wokwi (moze da gi nema kaj simulatorot)
    light: float | None = Field(default=None, ge=0)
    motion: bool | None = None
    ventilation: bool | None = None
    heating: bool | None = None
    cooling: bool | None = None
    lighting: bool | None = None


if __name__ == "__main__":
    from pydantic import ValidationError

    test_data = {
        "device_id": "sensor_01",
        "room_id": "A101",
        "temperature": 24.5,
        "humidity": 150,
        "occupancy": True,
        "power_w": 850,
        "timestamp": "2026-11-19T17:30:00+00:00"
    }

    try:
        sensor = SensorData.model_validate(test_data)

        print("Validation successful!")
        print(sensor.model_dump_json(indent=4))

    except ValidationError as error:
        print("Validation failed!")
        print(error)
