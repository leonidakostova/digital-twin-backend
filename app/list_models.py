"""
Gi pecati dostapnite System One modeli. Ne bara API kluc.
    python list_models.py
"""

import json
import urllib.request

from config import SYSTEM_ONE_URL


def main():
    request = urllib.request.Request(
        f"{SYSTEM_ONE_URL}/models",
        headers={"User-Agent": "digital-twin-backend"}
    )

    with urllib.request.urlopen(request, timeout=15) as response:
        data = json.load(response)

    if isinstance(data, dict):
        models = data.get("data") or data.get("models") or []
    else:
        models = data

    for model in models:
        if isinstance(model, dict):
            print(f"name: {model.get('name') or model.get('id')}")
            print(f"  pricing: {json.dumps(model.get('pricing'))}")
            print("-" * 40)
        else:
            print(model)


if __name__ == "__main__":
    main()