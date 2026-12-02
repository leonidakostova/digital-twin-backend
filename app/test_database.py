
import json
#from database import get_connection

from database import get_connection, BOOL_COLUMNS

def test_database():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("SELECT COUNT(*) FROM sensor_data")
        total_records = cursor.fetchone()[0]

        print("Database connection successful!")
        print(f"Total saved records: {total_records}")
        print("-" * 50)

        cursor.execute("""
            SELECT *
            FROM sensor_data
            ORDER BY id DESC
            LIMIT 5
        """)

        records = cursor.fetchall()

        print("Last 5 sensor records:\n")

        for record in records:
            data = dict(record)

            # data["occupancy"] = bool(data["occupancy"])
            # data["energy_waste"] = bool(data["energy_waste"])
            for column in BOOL_COLUMNS:
                if data.get(column) is not None:
                    data[column] = bool(data[column])
            data["alerts"] = json.loads(data["alerts"])

            print(json.dumps(data, indent=4))
            print("-" * 50)

    finally:
        connection.close()


if __name__ == "__main__":
    test_database()
