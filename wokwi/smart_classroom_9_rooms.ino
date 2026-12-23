#include <DHT.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <time.h>

// WiFi configuration
const char* ssid = "Wokwi-GUEST";
const char* password = "";

// MQTT configuration
const char* mqtt_server = "broker.hivemq.com";
const int mqtt_port = 1883;

char client_id[50];
char base_topic[80];

WiFiClient espClient;
PubSubClient client(espClient);

// Sensors (room A)
#define DHTPIN 15
#define DHTTYPE DHT22
#define TEMP_PIN 4
#define LIGHT_SENSOR_PIN 34
#define PIR_PIN 32

// LED outputs (room A)
#define VENTILATION_PIN 26
#define HEATING_PIN 27
#define COOLING_PIN 25
#define LIGHT_PIN 33

// Photoresistor parameters
const float GAMMA = 0.7;
const float RL10 = 50;

DHT dht(DHTPIN, DHTTYPE);
OneWire oneWire(TEMP_PIN);
DallasTemperature sensors(&oneWire);

// Simulated electrical power
const float VENTILATION_POWER = 100.0;
const float HEATING_POWER = 2000.0;
const float COOLING_POWER = 1500.0;
const float LIGHTING_POWER = 200.0;

// Timing
const unsigned long occupancyTimeout = 30000;
const unsigned long publishIntervalA = 5000;     // room A (real sensors)
const unsigned long publishIntervalSim = 10000;  // all the other rooms
const unsigned long sensorInterval = 2500;
const unsigned long dayLength = 600000;    // one simulated day = 10 minutes

unsigned long lastPublishA = 0;
unsigned long lastPublishSim = 0;
unsigned long lastMQTTAttempt = 0;
unsigned long lastSensorRead = 0;

struct Room {
  // Configuration
  const char* id;
  bool simulated;           // false = real sensors from the circuit
  float outsideAvg;         // average outside temperature (C)
  float leak;               // heat loss per step (higher = worse insulation)
  float maxLux;             // maximum daylight
  float heatGain;           // heat from equipment per step (servers, PCs)
  float baseHumidity;       // humidity of the empty room (%)
  int motionChance;         // chance of motion per step while in use (%)
  unsigned long useStart;   // when people start using it within the day (ms)
  unsigned long useEnd;     // when they stop using it within the day (ms)

  // Starting values
  float temperature;
  float humidity;

  // State (starts at zero / false)
  float lux;
  float power_w;
  bool motion;
  bool occupancy;
  bool ventilation;
  bool heating;
  bool cooling;
  bool lighting;
  unsigned long lastMotionTime;

  // Values set from the Serial Monitor (NAN / -1 = automatic)
  float manualTemp;
  float manualHum;
  float manualLux;
  int manualMotion;
};

// "id" must be the same as the room ID in the backend and in ROOM_MAP.
// Room A must stay first. To add a room, add one more line.
Room rooms[] = {
  // id        sim    out   leak  maxLux heat  hum   mot  start   end     temp  hum
  { "A",       false, 0.0,  0.0,  0.0,   0.0,  0.0,  0,   0,      0,      21.0, 45.0 }, // Ucilnica A
  { "B",       true,  20.0, 0.03, 600.0, 0.10, 45.0, 60,  120000, 400000, 22.0, 45.0 }, // Laboratorija B
  { "CAB1",    true,  10.0, 0.03, 400.0, 0.02, 42.0, 40,  0,      300000, 20.5, 42.0 }, // Kabinet 1
  { "CAB2",    true,  14.0, 0.02, 450.0, 0.02, 44.0, 40,  200000, 500000, 21.5, 44.0 }, // Kabinet 2
  { "CAB3",    true,  25.0, 0.03, 900.0, 0.02, 48.0, 40,  60000,  360000, 24.0, 48.0 }, // Kabinet 3
  { "STUDENT", true,  18.0, 0.03, 700.0, 0.03, 46.0, 70,  30000,  420000, 22.0, 46.0 }, // Studentska sluzba
  { "SERVER",  true,  18.0, 0.02, 50.0,  0.35, 35.0, 5,   0,      600000, 25.0, 35.0 }, // Serverska soba
  { "HALL",    true,  12.0, 0.04, 350.0, 0.00, 45.0, 30,  0,      600000, 20.0, 45.0 }, // Hodnik
  { "WC",      true,  16.0, 0.02, 150.0, 0.00, 58.0, 10,  0,      600000, 21.0, 58.0 }, // Toalet
};

const int ROOM_COUNT = sizeof(rooms) / sizeof(rooms[0]);

// MQTT connection
void reconnectMQTT() {

  if (client.connected() || WiFi.status() != WL_CONNECTED) {
    return;
  }

  if (millis() - lastMQTTAttempt < 5000) {
    return;
  }

  lastMQTTAttempt = millis();

  Serial.print("Connecting to MQTT...");

  if (client.connect(client_id)) {
    Serial.println("MQTT connected!");
    Serial.print("Subscribe to: ");
    Serial.print(base_topic);
    Serial.println("/room/+/telemetry");
  }
  else {
    Serial.print("MQTT failed. State: ");
    Serial.println(client.state());
  }
}

// Timestamp in UTC
String getTimestamp() {

  time_t now = time(nullptr);

  if (now < 1700000000) {
    return "null";
  }

  struct tm timeinfo;
  gmtime_r(&now, &timeinfo);

  char timestamp[30];
  strftime(timestamp, sizeof(timestamp), "%Y-%m-%dT%H:%M:%SZ", &timeinfo);

  return String("\"") + timestamp + "\"";
}

// Convert sensor value to valid JSON
String jsonNumber(float value) {

  if (!isfinite(value)) {
    return "null";
  }

  return String(value, 2);
}

// Room A: read the real sensors
void readSensors(Room& r) {

  r.humidity = dht.readHumidity();

  sensors.requestTemperatures();
  r.temperature = sensors.getTempCByIndex(0);

  if (r.temperature == DEVICE_DISCONNECTED_C) {
    r.temperature = NAN;
  }

  int analogValue = analogRead(LIGHT_SENSOR_PIN);
  float ratio = constrain(analogValue / 4095.0, 0.0001, 0.9999);
  float resistance = 10000.0 * ratio / (1.0 - ratio);

  r.lux = pow(RL10 * 1000 * pow(10, GAMMA) / resistance, 1 / GAMMA);
}

// Values typed in the Serial Monitor replace the simulated ones
void applyManual(Room& r) {

  if (!isnan(r.manualTemp))  r.temperature = r.manualTemp;
  if (!isnan(r.manualHum))   r.humidity = r.manualHum;
  if (!isnan(r.manualLux))   r.lux = r.manualLux;
  if (r.manualMotion >= 0)   r.motion = r.manualMotion == 1;
}

void clearManual(Room& r) {

  r.manualTemp = NAN;
  r.manualHum = NAN;
  r.manualLux = NAN;
  r.manualMotion = -1;
}

// Other rooms: simple physical model
void simulateRoom(Room& r) {

  unsigned long t = millis() % dayLength;
  float wave = sin(2.0 * PI * t / dayLength);
  float outside = r.outsideAvg + 10.0 * wave;

  // While the room is in use there is occasional motion
  bool inUse = t >= r.useStart && t < r.useEnd;
  r.motion = inUse && random(100) < r.motionChance;

  r.temperature += (outside - r.temperature) * r.leak;
  if (r.heating)   r.temperature += 0.8;
  if (r.cooling)   r.temperature -= 0.8;
  if (r.occupancy) r.temperature += 0.02;
  r.temperature += r.heatGain;
  r.temperature += random(-5, 6) / 100.0;

  r.humidity += (r.baseHumidity - r.humidity) * 0.02;
  if (r.occupancy)   r.humidity += 0.8;
  if (r.ventilation) r.humidity -= 1.5;
  r.humidity += random(-20, 21) / 100.0;
  r.humidity = constrain(r.humidity, 0.0f, 100.0f);

  r.lux = r.maxLux * (0.5 + 0.5 * wave) + random(0, 6);

  applyManual(r);
}

void updateOccupancy(Room& r) {

  if (r.motion) {
    r.occupancy = true;
    r.lastMotionTime = millis();
  }
  else if (r.occupancy && millis() - r.lastMotionTime >= occupancyTimeout) {
    r.occupancy = false;
  }
}

// The same automation rules for every room
void controlRoom(Room& r) {

  if (!isnan(r.humidity)) {
    if (r.humidity > 65)      r.ventilation = true;
    else if (r.humidity < 55) r.ventilation = false;
  }

  if (!isnan(r.temperature)) {
    if (r.temperature < 20) {
      r.heating = true;
      r.cooling = false;
    }
    else if (r.temperature > 27) {
      r.cooling = true;
      r.heating = false;
    }

    if (r.temperature >= 23) r.heating = false;
    if (r.temperature <= 24) r.cooling = false;
  }
  else {
    r.heating = false;
    r.cooling = false;
  }

  if (!r.occupancy)     r.lighting = false;
  else if (r.lux < 300) r.lighting = true;
  else if (r.lux > 400) r.lighting = false;

  r.power_w = 0.0;
  if (r.ventilation) r.power_w += VENTILATION_POWER;
  if (r.heating)     r.power_w += HEATING_POWER;
  if (r.cooling)     r.power_w += COOLING_POWER;
  if (r.lighting)    r.power_w += LIGHTING_POWER;
}

// Publish JSON data for one room
void publishRoom(const Room& r) {

  char topic[120];
  snprintf(topic, sizeof(topic), "%s/room/%s/telemetry", base_topic, r.id);

  String payload = "{";
  payload += "\"room_id\":\"" + String(r.id) + "\",";
  payload += "\"temperature\":" + jsonNumber(r.temperature) + ",";
  payload += "\"humidity\":" + jsonNumber(r.humidity) + ",";
  payload += "\"light\":" + jsonNumber(r.lux) + ",";
  payload += "\"motion\":" + String(r.motion ? "true" : "false") + ",";
  payload += "\"occupancy\":" + String(r.occupancy ? "true" : "false") + ",";
  payload += "\"ventilation\":" + String(r.ventilation ? "true" : "false") + ",";
  payload += "\"heating\":" + String(r.heating ? "true" : "false") + ",";
  payload += "\"cooling\":" + String(r.cooling ? "true" : "false") + ",";
  payload += "\"lighting\":" + String(r.lighting ? "true" : "false") + ",";
  payload += "\"power_w\":" + String(r.power_w, 2) + ",";
  payload += "\"timestamp\":" + getTimestamp();
  payload += "}";

  if (client.publish(topic, payload.c_str())) {
    Serial.println(payload);
  }
  else {
    Serial.print("MQTT publish failed for room ");
    Serial.println(r.id);
  }
}

void printHelp() {

  Serial.println("Commands: <room> temp 30 | hum 70 | light 100 | motion on/off | auto");
  Serial.print("Rooms:");
  for (int i = 1; i < ROOM_COUNT; i++) {
    Serial.print(" ");
    Serial.print(rooms[i].id);
  }
  Serial.println();
}

// Example: "B temp 30", "SERVER hum 70", "WC motion on", "B auto"
void handleCommand(char* line) {

  char* id = strtok(line, " ");
  char* what = strtok(NULL, " ");
  char* value = strtok(NULL, " ");

  if (id == NULL) {
    return;
  }

  Room* r = NULL;
  for (int i = 0; i < ROOM_COUNT; i++) {
    if (strcasecmp(id, rooms[i].id) == 0) {
      r = &rooms[i];
    }
  }

  if (r == NULL || what == NULL) {
    printHelp();
    return;
  }

  if (!r->simulated) {
    Serial.println("This room uses the real sensors: click on them.");
    return;
  }

  // Numeric value, if there is one
  float number = NAN;
  if (value != NULL) {
    char* end;
    float parsed = strtod(value, &end);
    if (end != value && *end == 0) {
      number = parsed;
    }
  }
  bool hasNumber = isfinite(number);

  if (strcasecmp(what, "auto") == 0) {
    clearManual(*r);
  }
  else if (strcasecmp(what, "temp") == 0 && hasNumber) {
    r->manualTemp = number;
  }
  else if (strcasecmp(what, "hum") == 0 && hasNumber) {
    r->manualHum = constrain(number, 0.0f, 100.0f);
  }
  else if (strcasecmp(what, "light") == 0 && hasNumber) {
    r->manualLux = number < 0 ? 0 : number;
  }
  else if (strcasecmp(what, "motion") == 0 && value != NULL &&
           strcasecmp(value, "on") == 0) {
    r->manualMotion = 1;
  }
  else if (strcasecmp(what, "motion") == 0 && value != NULL &&
           strcasecmp(value, "off") == 0) {
    r->manualMotion = 0;
    r->occupancy = false;    // empty at once, without the 30 s wait
  }
  else {
    printHelp();
    return;
  }

  // Show the change immediately
  applyManual(*r);
  updateOccupancy(*r);
  controlRoom(*r);

  if (client.connected()) {
    publishRoom(*r);
  }
}

void readCommands() {

  static char line[60];
  static unsigned int length = 0;

  while (Serial.available() > 0) {

    char c = Serial.read();

    if (c == '\n' || c == '\r') {
      line[length] = 0;
      handleCommand(line);
      length = 0;
    }
    else if (length < sizeof(line) - 1) {
      line[length++] = c;
    }
  }
}

void setup() {

  Serial.begin(115200);

  for (int i = 0; i < ROOM_COUNT; i++) {
    clearManual(rooms[i]);
  }

  dht.begin();
  sensors.begin();

  pinMode(LIGHT_SENSOR_PIN, INPUT);
  pinMode(PIR_PIN, INPUT);

  pinMode(VENTILATION_PIN, OUTPUT);
  pinMode(HEATING_PIN, OUTPUT);
  pinMode(COOLING_PIN, OUTPUT);
  pinMode(LIGHT_PIN, OUTPUT);

  // WiFi connection
  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);
  WiFi.setAutoReconnect(true);

  Serial.println("Connecting to WiFi...");

  unsigned long startTime = millis();

  while (WiFi.status() != WL_CONNECTED && millis() - startTime < 15000) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("WiFi connected!");
    Serial.println(WiFi.localIP());
  }

  String mac = WiFi.macAddress();
  mac.replace(":", "");

  // Wokwi can give every simulation the same MAC, so a random part is added:
  // two devices with the same client ID disconnect each other
  snprintf(client_id, sizeof(client_id), "SmartClassroom-%s-%04lx",
           mac.c_str(), (unsigned long)random(0x10000));
  snprintf(base_topic, sizeof(base_topic), "smartclassroom/test/%s", mac.c_str());

  configTime(0, 0, "pool.ntp.org", "time.nist.gov");

  client.setServer(mqtt_server, mqtt_port);
  client.setBufferSize(1024);
  client.setSocketTimeout(3);

  printHelp();
}

void loop() {

  reconnectMQTT();
  client.loop();
  readCommands();

  // The PIR of room A is read all the time so no motion is missed
  rooms[0].motion = digitalRead(PIR_PIN) == HIGH;
  updateOccupancy(rooms[0]);

  if (millis() - lastSensorRead >= sensorInterval) {

    lastSensorRead = millis();

    for (int i = 0; i < ROOM_COUNT; i++) {
      if (rooms[i].simulated) {
        simulateRoom(rooms[i]);
        updateOccupancy(rooms[i]);
      }
      else {
        readSensors(rooms[i]);
      }
      controlRoom(rooms[i]);
    }

    // The LEDs show room A
    digitalWrite(VENTILATION_PIN, rooms[0].ventilation ? HIGH : LOW);
    digitalWrite(HEATING_PIN, rooms[0].heating ? HIGH : LOW);
    digitalWrite(COOLING_PIN, rooms[0].cooling ? HIGH : LOW);
    digitalWrite(LIGHT_PIN, rooms[0].lighting ? HIGH : LOW);
  }

  // Room A every 5 seconds
  if (client.connected() && millis() - lastPublishA >= publishIntervalA) {
    lastPublishA = millis();
    publishRoom(rooms[0]);
  }

  // The other rooms every 10 seconds
  if (client.connected() && millis() - lastPublishSim >= publishIntervalSim) {
    lastPublishSim = millis();
    for (int i = 1; i < ROOM_COUNT; i++) {
      publishRoom(rooms[i]);
    }
  }

  delay(20);
}
