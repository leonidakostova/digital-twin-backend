
import sqlite3
import json
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent.parent / "digital_twin.db"


# Koloni za Wokwi. Ako bazata e stara, se dodavaat avtomatski.
EXTRA_COLUMNS = {
    "light": "REAL",
    "motion": "INTEGER",
    "ventilation": "INTEGER",
    "heating": "INTEGER",
    "cooling": "INTEGER",
    "lighting": "INTEGER",
}

BOOL_COLUMNS = ["occupancy", "energy_waste", "motion",
                "ventilation", "heating", "cooling", "lighting"]

def get_connection():
    # timeout + WAL: API-to i subscriber-ot ja koristat bazata istovremeno
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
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


        existing = {row["name"] for row in
                    connection.execute("PRAGMA table_info(sensor_data)")}

        for column, column_type in EXTRA_COLUMNS.items():
            if column not in existing:
                connection.execute(
                    f"ALTER TABLE sensor_data ADD COLUMN {column} {column_type}"
                )

        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_sensor_room "
            "ON sensor_data(room_id, id)"
        )

        # Odluki od System One (Jev / Clef)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id TEXT NOT NULL,
                sensor_data_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                model TEXT,
                action TEXT,
                action_confidence REAL,
                action_probabilities TEXT NOT NULL,
                comfort_score REAL,
                comfort_max INTEGER,
                energy_waste_probability REAL,
                credits TEXT,
                FOREIGN KEY (sensor_data_id) REFERENCES sensor_data(id)
            )
        """)

        connection.commit()
        print("Database initialized successfully!")

    finally:
        connection.close()


def to_db_bool(value):
    return None if value is None else int(value)


def save_sensor_data(data):
    connection = get_connection()

    try:
        connection.execute("""
            INSERT INTO sensor_data (
                device_id, room_id, temperature, humidity, occupancy,
                power_w, timestamp, energy_kwh, energy_cost_mkd,
                energy_waste, alerts,
                light, motion, ventilation, heating, cooling, lighting
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            json.dumps(data["alerts"]),
            data.get("light"),
            to_db_bool(data.get("motion")),
            to_db_bool(data.get("ventilation")),
            to_db_bool(data.get("heating")),
            to_db_bool(data.get("cooling")),
            to_db_bool(data.get("lighting")),
        ))

        connection.commit()
        print("Sensor data saved to database!")

    finally:
        connection.close()


def save_decision(room_id, sensor_data_id, created_at, decision):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO decisions (
                room_id, sensor_data_id, created_at, model, action,
                action_confidence, action_probabilities, comfort_score,
                comfort_max, energy_waste_probability, credits
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            room_id,
            sensor_data_id,
            created_at,
            decision.get("model"),
            decision.get("action"),
            decision.get("action_confidence"),
            json.dumps(decision.get("action_probabilities", {})),
            decision.get("comfort_score"),
            decision.get("comfort_max"),
            decision.get("energy_waste_probability"),
            decision.get("credits"),
        ))

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


if __name__ == "__main__":
    init_database()
    print(f"Database location: {DB_PATH}")
