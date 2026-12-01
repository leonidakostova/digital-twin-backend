
import sqlite3
import json
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent.parent / "digital_twin.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_database():
    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS sensor_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                room_id TEXT NOT NULL,
                temperature REAL NOT NULL,
                humidity REAL NOT NULL,
                occupancy INTEGER NOT NULL,
                power_w REAL NOT NULL,
                timestamp TEXT NOT NULL,
                energy_kwh REAL NOT NULL,
                energy_cost_mkd REAL NOT NULL,
                energy_waste INTEGER NOT NULL,
                alerts TEXT NOT NULL
            )
        """)

        connection.commit()
        print("Database initialized successfully!")

    finally:
        connection.close()


def save_sensor_data(data):
    connection = get_connection()

    try:
        connection.execute("""
            INSERT INTO sensor_data (
                device_id,
                room_id,
                temperature,
                humidity,
                occupancy,
                power_w,
                timestamp,
                energy_kwh,
                energy_cost_mkd,
                energy_waste,
                alerts
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["device_id"],
            data["room_id"],
            data["temperature"],
            data["humidity"],
            int(data["occupancy"]),
            data["power_w"],
            data["timestamp"],
            data["energy_kwh"],
            data["energy_cost_mkd"],
            int(data["energy_waste"]),
            json.dumps(data["alerts"])
        ))

        connection.commit()
        print("Sensor data saved to database!")

    finally:
        connection.close()


if __name__ == "__main__":
    init_database()
    print(f"Database location: {DB_PATH}")
