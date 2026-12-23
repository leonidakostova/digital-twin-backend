
import json

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager, closing

#from database import get_connection, init_database

from datetime import datetime, timezone

from database import (get_connection, init_database, save_decision,
                      BOOL_COLUMNS)
from decision_engine import decide, DecisionError

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    yield


app = FastAPI(
    title="Faculty Digital Twin API",
    description="Backend API for smart faculty monitoring",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"]

)


def format_record(record):
    data = dict(record)

    for column in BOOL_COLUMNS:
        if data.get(column) is not None:
            data[column] = bool(data[column])
    data["alerts"] = json.loads(data["alerts"])

    return data


@app.get("/")
def root():
    return {
        "message": "Faculty Digital Twin API is running",
        "status": "online",
        "version": "1.0.0"
    }


@app.get("/rooms")
def get_rooms():
    with closing(get_connection()) as connection:
        records = connection.execute("""
            SELECT DISTINCT room_id
            FROM sensor_data
            ORDER BY room_id
        """).fetchall()

        return [record["room_id"] for record in records]


@app.get("/telemetry")
def get_telemetry(
    room_id: str | None = None,
    limit: int = Query(default=100, ge=1, le=1000)
):
    with closing(get_connection()) as connection:

        if room_id:
            records = connection.execute("""
                SELECT *
                FROM sensor_data
                WHERE room_id = ?
                ORDER BY id DESC
                LIMIT ?
            """, (room_id, limit)).fetchall()

        else:
            records = connection.execute("""
                SELECT *
                FROM sensor_data
                ORDER BY id DESC
                LIMIT ?
            """, (limit,)).fetchall()

        return [format_record(record) for record in records]


@app.get("/rooms/{room_id}/latest")
def get_latest_room_data(room_id: str):
    with closing(get_connection()) as connection:
        record = connection.execute("""
            SELECT *
            FROM sensor_data
            WHERE room_id = ?
            ORDER BY id DESC
            LIMIT 1
        """, (room_id,)).fetchone()

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Room data not found"
            )

        return format_record(record)


@app.get("/statistics")
def get_statistics(room_id: str | None = None):
    with closing(get_connection()) as connection:

        query = """
            SELECT
                COUNT(*) AS total_records,
                ROUND(AVG(temperature), 2) AS avg_temperature,
                ROUND(AVG(humidity), 2) AS avg_humidity,
                ROUND(AVG(power_w), 2) AS avg_power_w,
                ROUND(COALESCE(SUM(energy_kwh), 0), 6)
                    AS total_energy_kwh,
                ROUND(COALESCE(SUM(energy_cost_mkd), 0), 6)
                    AS total_cost_mkd,
                COALESCE(SUM(energy_waste), 0)
                    AS energy_waste_events,
                ROUND(COALESCE(SUM(
                    CASE
                        WHEN energy_waste = 1 THEN energy_kwh
                        ELSE 0
                    END
                ), 0), 6) AS wasted_energy_kwh
            FROM sensor_data
        """

        if room_id:
            query += " WHERE room_id = ?"
            record = connection.execute(
                query, (room_id,)
            ).fetchone()

        else:
            record = connection.execute(query).fetchone()

        return dict(record)


@app.get("/alerts")
def get_alerts(
    limit: int = Query(default=50, ge=1, le=1000)
):
    with closing(get_connection()) as connection:
        records = connection.execute("""
            SELECT *
            FROM sensor_data
            WHERE alerts != '[]'
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [format_record(record) for record in records]



# ---------------- System One (Jev / Clef) ----------------

def format_decision(record):
    data = dict(record)
    data["action_probabilities"] = json.loads(data["action_probabilities"])
    return data


@app.post("/rooms/{room_id}/decision")
def create_room_decision(room_id: str):
    # Sekoj povik trosi krediti!
    with closing(get_connection()) as connection:
        record = connection.execute("""
            SELECT *
            FROM sensor_data
            WHERE room_id = ?
            ORDER BY id DESC
            LIMIT 1
        """, (room_id,)).fetchone()

    if record is None:
        raise HTTPException(status_code=404, detail="Room data not found")

    latest = format_record(record)

    try:
        decision = decide(latest)
    except DecisionError as error:
        raise HTTPException(status_code=502, detail=str(error))

    created_at = datetime.now(timezone.utc).isoformat()
    decision_id = save_decision(room_id, latest["id"], created_at, decision)

    return {
        "id": decision_id,
        "room_id": room_id,
        "sensor_data_id": latest["id"],
        "created_at": created_at,
        **decision,
    }


@app.get("/rooms/{room_id}/decision")
def get_latest_room_decision(room_id: str):
    with closing(get_connection()) as connection:
        record = connection.execute("""
            SELECT *
            FROM decisions
            WHERE room_id = ?
            ORDER BY id DESC
            LIMIT 1
        """, (room_id,)).fetchone()

    if record is None:
        raise HTTPException(status_code=404, detail="No decision yet")

    return format_decision(record)