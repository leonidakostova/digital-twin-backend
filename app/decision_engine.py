"""
'Mozokot' na digital twin-ot: ja prakja sostojbata na sobata
do System One (Jev/Clef) i dobiva strukturirani odluki nazad.
"""

import json
import urllib.error
import urllib.request

from config import (SYSTEM_ONE_URL, SYSTEM_ONE_API_KEY,
                    SYSTEM_ONE_MODEL, SYSTEM_ONE_TIMEOUT)


class DecisionError(Exception):
    pass


# Sekoe prasanje kosta krediti, zatoa samo 3.
QUESTIONS = {
    "action": {
        "type": "choice",
        "instructions": (
            "You control a university classroom. Based on the sensor "
            "readings and the current device states, choose the single "
            "most important action to take now."
        ),
        "criteria": {
            "no_action": "Everything is fine, keep the current state",
            "start_cooling": "Room is too warm and should be cooled",
            "start_heating": "Room is too cold and should be heated",
            "ventilate": "Air should be refreshed (high humidity or stuffy room)",
            "lights_off": "Lights are on but not needed",
            "turn_off_all": "Room is empty and devices are wasting energy",
        },
    },
    "comfort": {
        "type": "score",
        "instructions": (
            "Rate the thermal and lighting comfort for students "
            "currently in the room."
        ),
        "criteria": [
            "Very uncomfortable",
            "Uncomfortable",
            "Acceptable",
            "Comfortable",
            "Very comfortable",
        ],
    },
    "energy_waste": {
        "type": "noul",
        "instructions": (
            "Is electricity being wasted in this room right now "
            "(devices running that nobody needs)?"
        ),
    },
}


def build_state(record: dict) -> dict:
    return {
        "room_id": record["room_id"],
        "measured_at": record["timestamp"],
        "temperature_c": record["temperature"],
        "humidity_percent": record["humidity"],
        "light_lux": record.get("light"),
        "people_present": record["occupancy"],
        "devices_on": {
            "ventilation": record.get("ventilation"),
            "heating": record.get("heating"),
            "cooling": record.get("cooling"),
            "lighting": record.get("lighting"),
        },
        "power_w": record["power_w"],
        "comfort_range_c": [18, 26],
    }


def ask_system_one(state: dict) -> dict:
    if not SYSTEM_ONE_API_KEY:
        raise DecisionError("SYSTEM_ONE_API_KEY is not set")

    if not SYSTEM_ONE_MODEL:
        raise DecisionError(
            "SYSTEM_ONE_MODEL is not set (run: python list_models.py)"
        )

    body = json.dumps({
        "model": SYSTEM_ONE_MODEL,
        "state": state,
        "questions": QUESTIONS,
    }).encode("utf-8")

    request = urllib.request.Request(
        f"{SYSTEM_ONE_URL}/systemone",
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {SYSTEM_ONE_API_KEY}",
            "Content-Type": "application/json",
            "User-Agent": "digital-twin-backend",
        },
    )

    try:
        with urllib.request.urlopen(
                request, timeout=SYSTEM_ONE_TIMEOUT) as response:
            data = json.load(response)
            credits = response.headers.get("X-System-One-Credits")

    except urllib.error.HTTPError as error:
        code = error.headers.get("X-System-One-Error-Code")
        detail = error.read().decode("utf-8", errors="replace")[:300]
        raise DecisionError(
            f"System One HTTP {error.code} ({code}): {detail}"
        ) from error

    except (urllib.error.URLError, TimeoutError) as error:
        raise DecisionError(f"System One unreachable: {error}") from error

    answers = data.get("answers", {})
    action = answers.get("action", {})
    comfort = answers.get("comfort", {})
    waste = answers.get("energy_waste", {})

    return {
        "model": data.get("model", SYSTEM_ONE_MODEL),
        "action": action.get("choice"),
        "action_confidence": action.get("confidence"),
        "action_probabilities": action.get("probabilities", {}),
        "comfort_score": comfort.get("score"),
        "comfort_max": len(QUESTIONS["comfort"]["criteria"]) - 1,
        "energy_waste_probability": waste.get("noul"),
        "credits": credits,
    }


def decide(record: dict) -> dict:
    state = build_state(record)
    result = ask_system_one(state)
    result["state"] = state
    return result