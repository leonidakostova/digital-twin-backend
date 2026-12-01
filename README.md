# Digital Twin – Smart Energy Monitoring Backend

**An IoT-based Digital Twin platform for monitoring, analyzing, and optimizing energy consumption in university facilities.**

## Overview

Digital Twin is an IoT-based project that aims to create a digital representation of physical university spaces, enabling real-time monitoring, data analysis, and intelligent energy optimization.

The system collects environmental and occupancy-related data from sensors installed in university classrooms and transmits it through MQTT to a centralized backend. The backend processes incoming data, stores measurements in a database, and provides a foundation for visualization, AI-powered analysis, and energy optimization.

The initial implementation focuses on a single-room prototype, with the possibility of expanding the system to multiple classrooms and university facilities.

## Project Objectives

- Monitor environmental conditions such as temperature and humidity.
- Detect room occupancy and activity using sensors.
- Collect and process real-time IoT sensor data.
- Store historical measurements for further analysis.
- Analyze energy consumption and identify opportunities for optimization.
- Support AI-based recommendations and mathematical optimization.
- Reduce unnecessary energy consumption and operational costs.

## System Architecture

The platform consists of several interconnected components:

1. **Physical Sensor Layer** – ESP32-based hardware collects data from environmental and occupancy sensors.
2. **Communication Layer** – MQTT enables communication between sensor devices and the backend.
3. **Backend Layer** – A Python-based backend receives, validates, and processes incoming data.
4. **Database Layer** – Sensor measurements are stored for historical analysis.
5. **Visualization Layer** – A dashboard provides an overview of room conditions and collected data.
6. **Intelligence and Optimization Layer** – AI-based analysis and mathematical optimization support energy-saving decisions.

## Technologies

| Technology | Purpose |
|---|---|
| Python 3.11 | Backend development |
| FastAPI | Backend API framework |
| Paho-MQTT | MQTT communication |
| SQLite | Local database |
| Pydantic | Data validation |
| Uvicorn | ASGI server |
| ESP32 | IoT hardware platform |

## Project Structure

```text
digital-twin-backend/
│
├── app/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── mqtt_subscriber.py
│   ├── data_adapter.py
│   ├── data_processor.py
│   ├── test_database.py
│   └── test_imports.py
│
├── simulator/
│   └── virtual_sensor.py
│
├── digital_twin.db
├── requirements.txt
├── README.md
└── .gitignore
```

## Getting Started

### Prerequisites

- Python 3.11 or newer
- pip
- Git

### 1. Clone the repository

```bash
git clone https://github.com/leonidakostova/digital-twin-backend.git
cd digital-twin-backend
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows:**
```powershell
.venv\Scripts\activate
```

**Linux / macOS:**
```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the backend

```bash
uvicorn app.main:app --reload
```

The API documentation, if enabled in the FastAPI application, is available at:

```text
http://127.0.0.1:8000/docs
```

## Data Flow

```text
Physical Sensors (ESP32)
          |
          v
     MQTT Broker
          |
          v
   MQTT Subscriber
          |
          v
    Data Adapter
          |
          v
   Data Processor
          |
          v
       Database
          |
          v
   API / Dashboard
          |
          v
 AI Analysis & Optimization
```

## Development Roadmap

- [x] Initial Python backend project setup
- [x] FastAPI environment configuration
- [x] MQTT library integration
- [x] Initial database implementation
- [x] Virtual sensor simulator
- [ ] Complete real-time MQTT integration with physical sensors
- [ ] Expand sensor data processing and validation
- [ ] Integrate cloud database storage
- [ ] Develop the monitoring dashboard
- [ ] Integrate AI-powered analysis
- [ ] Implement mathematical energy optimization
- [ ] Evaluate energy savings and economic benefits

## Project Vision

The long-term vision is to develop a scalable Digital Twin platform that helps universities make data-driven decisions about facility management and energy consumption.

By combining IoT technologies, real-time data processing, artificial intelligence, and mathematical optimization, the system aims to improve energy efficiency, reduce operational costs, and support more sustainable university facilities.

---

**Project:** Digital Twin – Smart Energy Monitoring  
**Repository:** [digital-twin-backend](https://github.com/leonidakostova/digital-twin-backend)
