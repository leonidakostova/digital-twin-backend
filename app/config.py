import os

# ---------------- MQTT ----------------
# Wokwi ne moze da stigne do localhost, zatoa koristime javen broker
BROKER_HOST = "broker.hivemq.com"
BROKER_PORT = 1883

TOPIC_PREFIX = "smartclassroom/test"
TELEMETRY_TOPIC = f"{TOPIC_PREFIX}/+/room/+/telemetry"

# ---------------- System One ----------------
# API klucot NIKOGAS vo kodot i na Git
SYSTEM_ONE_URL = "https://system-one.dev/v1"
SYSTEM_ONE_API_KEY = os.getenv("SYSTEM_ONE_API_KEY")
SYSTEM_ONE_MODEL = os.getenv("SYSTEM_ONE_MODEL")
SYSTEM_ONE_TIMEOUT = 15