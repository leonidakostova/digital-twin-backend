"""
Pravi kopija od bazata vo papkata snapshots/ za da se kaci na Git.
    python export_snapshot.py
"""

import sqlite3
from datetime import datetime
from pathlib import Path

from database import DB_PATH

SNAPSHOT_DIR = Path(__file__).resolve().parent.parent / "snapshots"


def main():
    SNAPSHOT_DIR.mkdir(exist_ok=True)

    name = f"demo_{datetime.now():%Y-%m-%d_%H-%M}.db"
    target = SNAPSHOT_DIR / name

    source = sqlite3.connect(DB_PATH)
    destination = sqlite3.connect(target)

    # backup() pravilno kopira i dodeka subscriber-ot zapisuva
    with destination:
        source.backup(destination)

    count = destination.execute(
        "SELECT COUNT(*) FROM sensor_data").fetchone()[0]

    source.close()
    destination.close()

    print(f"Snapshot saved: {target}")
    print(f"Records: {count}")


if __name__ == "__main__":
    main()