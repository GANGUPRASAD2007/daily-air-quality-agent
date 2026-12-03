# Daily Air Quality Action Agent

[![GitHub](https://img.shields.io/badge/GitHub-GANGUPRASAD2007-181717?logo=github&logoColor=white)](https://github.com/GANGUPRASAD2007/daily-air-quality-agent)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://python.org)
[![IBM watsonx.ai](https://img.shields.io/badge/IBM-watsonx.ai%20Granite-052FAD?logo=ibm&logoColor=white)](https://www.ibm.com/watsonx)

> **Problem Statement #15** — A multi-agent AI system powered by **IBM watsonx.ai (Granite models)**, a RAG knowledge base over air-quality guidelines, a Python/Flask backend, a Java companion microservice, and a 3D glassmorphism HTML/JS frontend.

**🔗 Repository:** https://github.com/GANGUPRASAD2007/daily-air-quality-agent
**👤 Author:** [@GANGUPRASAD2007](https://github.com/GANGUPRASAD2007)

---

## Architecture Overview

```
┌────────────────────────────────────────────────────────────────┐
│  Browser (HTML / CSS / JS)                                     │
│   • Location / profile inputs                                  │
│   • AQI badge + forecast bar                                   │
│   • 4-agent result tabs                                        │
└────────────────────┬───────────────────────────────────────────┘
                     │  POST /api/analyze
                     ▼
┌────────────────────────────────────────────────────────────────┐
│  Flask Backend  (app.py)                                       │
│   ├── RAG Engine  (rag_engine.py)                              │
│   │    └── TF-IDF or sentence-transformer retrieval            │
│   │         over data/aqi_guidelines.md                        │
│   └── Agent Pipeline  (agents.py)                             │
│        ├── Agent 1: AQI Data Agent     ─▶ IBM Granite          │
│        ├── Agent 2: Forecasting Agent  ─▶ IBM Granite          │
│        ├── Agent 3: Health Advisory    ─▶ IBM Granite          │
│        └── Agent 4: Community Action  ─▶ IBM Granite          │
│                                                                │
│        (each agent has a deterministic fallback when           │
│         watsonx credentials are not configured)                │
└────────────────────┬───────────────────────────────────────────┘
                     │  POST /evaluate  (optional)
                     ▼
┌────────────────────────────────────────────────────────────────┐
│  Java Microservice  (java-alert-service/)                      │
│   • Severity tier, priority score (1–5), alert tags            │
│   • Runs on http://localhost:8080                               │
│   • No external dependencies — pure JDK 11+                   │
└────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
daily-air-quality-agent/
├── .env.example                  # Credential placeholders
├── requirements.txt              # Python dependencies
├── app.py                        # Flask application
├── rag_engine.py                 # RAG retrieval engine
├── agents.py                     # 4-agent pipeline
├── data/
│   └── aqi_guidelines.md         # RAG knowledge base
├── templates/
│   └── index.html                # Frontend HTML
├── static/
│   ├── style.css                 # Styles
│   └── app.js                    # Frontend JavaScript
└── java-alert-service/
    ├── pom.xml                   # Maven build descriptor
    ├── run-java.sh               # Linux/macOS run script
    ├── run-java.ps1              # Windows PowerShell run script
    └── src/main/java/com/aqi/
        └── AlertEvaluatorApp.java
```

---

## Prerequisites

| Tool | Version | Required for |
|------|---------|-------------|
| Python | 3.10+ | Flask backend |
| Java JDK | 11+ | Java microservice |
| Maven | 3.8+ (optional) | Build Java fat JAR |
| IBM Cloud account | — | watsonx.ai (optional) |

---

## Quick Start (Local — works fully offline)

### 1. Clone & configure environment

```bash
git clone <your-repo-url>
cd daily-air-quality-agent

# Copy and edit credentials (optional for offline testing)
cp .env.example .env
# Edit .env — set IBM_CLOUD_API_KEY, WATSONX_PROJECT_ID, WATSONX_URL
# Leave them as placeholders for the offline fallback mode
```

### 2. Create Python virtual environment & install dependencies

```bash
python -m venv .venv

# macOS / Linux:
source .venv/bin/activate

# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

> **Offline mode:** The app works fully without watsonx.ai credentials.
> The 4 agents automatically fall back to deterministic rule-based responses
> grounded in the AQI guidelines knowledge base.

### 3. Start the Java Alert Evaluator Service (optional but recommended)

**Linux / macOS:**
```bash
cd java-alert-service
chmod +x run-java.sh
./run-java.sh           # defaults to port 8080
# ./run-java.sh 9090    # custom port
```

**Windows PowerShell:**
```powershell
cd java-alert-service
.\run-java.ps1          # defaults to port 8080
# .\run-java.ps1 -Port 9090
```

> If Java is not available or the service is not running, the Python backend
> falls back gracefully — alert tags simply won't appear in the UI.

**Verify Java service:**
```bash
curl http://localhost:8080/health
# → {"status":"ok","service":"AQI Alert Evaluator","version":"1.0.0"}
```

### 4. Start the Flask backend

```bash
# From the project root (daily-air-quality-agent/)
python app.py
# → Starting Daily AQI Action Agent on port 5000
```

### 5. Open the app

Open your browser at: **http://localhost:5000**

---

## Using the App

1. **Select a sample city** from the dropdown (8 real-world cities with preloaded AQI data).
2. Or enter a **custom city name** and manually supply an AQI / PM2.5 value.
3. Fill in your **age group**, **health sensitivity**, and **today's activity plan**.
4. Click **Analyse Air Quality**.
5. The dashboard shows:
   - **AQI badge** with colour-coded severity
   - **3-day forecast bar** with risk colours
   - **Java alert tags** (if the Java service is running)
   - **4 agent tabs**: AQI & RAG Insights, Forecast Outlook, Health Actions, Community & Policy

---

## Configuring IBM watsonx.ai (Granite)

1. Create an IBM Cloud account: https://cloud.ibm.com
2. Provision **watsonx.ai** and note your **Project ID**.
3. Generate an **IBM Cloud API Key**: IBM Cloud → Manage → Access → API Keys.
4. Add to `.env`:
   ```
   IBM_CLOUD_API_KEY=your_actual_key
   WATSONX_PROJECT_ID=your_actual_project_id
   WATSONX_URL=https://us-south.ml.cloud.ibm.com
   ```
5. Install the watsonx SDK (not in requirements.txt by default to allow offline use):
   ```bash
   pip install ibm-watsonx-ai==1.0.10
   ```
6. Restart `python app.py` — the agents will now call **ibm/granite-13b-chat-v2**.

> The model ID can be changed to `ibm/granite-3b-code-instruct` or any
> supported Granite model by editing `_call_granite()` in `agents.py`.

---

## REST API Reference

### `GET /health`
Returns service health.
```json
{ "status": "ok", "service": "Daily AQI Action Agent", "timestamp": "..." }
```

### `GET /api/sample-cities`
Returns the list of built-in sample cities with their AQI data.

### `POST /api/analyze`
Request body:
```json
{
  "location": "Delhi",
  "aqi": 187,
  "pm25": 92.4,
  "forecast_days": 3,
  "age_group": "adult",
  "health_sensitivity": "asthma",
  "activity_plan": "morning jog and office commute"
}
```
Response: full multi-agent analysis JSON with `agents.aqi_agent`, `agents.forecast_agent`, `agents.health_agent`, `agents.community_agent`, and optional `java_alerts`.

### Java service: `POST /evaluate`
```json
{ "aqi": 187, "pm25": 92.4, "forecast": [{"aqi": 203}, {"aqi": 165}] }
```
Response:
```json
{
  "severityTier": "UNHEALTHY",
  "priorityScore": 4,
  "alertTags": ["MASK_REQUIRED", "LIMIT_OUTDOOR_EXERCISE", "HIGH_RISK_FORECAST"],
  "recommendation": "Wear N95/FFP2 mask outdoors…"
}
```

---

## Sample Test Prompts (curl)

```bash
# Health analysis for a child with asthma in Delhi
curl -s -X POST http://localhost:5000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"location":"Delhi","age_group":"child","health_sensitivity":"asthma","activity_plan":"school commute and outdoor PE class"}'

# Custom AQI reading
curl -s -X POST http://localhost:5000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"location":"My City","aqi":235,"pm25":155.0,"age_group":"elderly","health_sensitivity":"cardiovascular","activity_plan":"morning walk"}'

# Healthy adult in a clean city
curl -s -X POST http://localhost:5000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"location":"New York","age_group":"adult","health_sensitivity":"none","activity_plan":"cycling to work"}'
```

---

## Deployment on IBM Cloud Code Engine

### Option A — Deploy as a container

1. Build a Docker image:
   ```bash
   docker build -t daily-aqi-agent .
   ```
2. Push to IBM Container Registry:
   ```bash
   ibmcloud cr login
   ibmcloud cr namespace-add <your-namespace>
   docker tag daily-aqi-agent us.icr.io/<your-namespace>/daily-aqi-agent:latest
   docker push us.icr.io/<your-namespace>/daily-aqi-agent:latest
   ```
3. Deploy on Code Engine:
   ```bash
   ibmcloud ce application create \
     --name daily-aqi-agent \
     --image us.icr.io/<your-namespace>/daily-aqi-agent:latest \
     --port 5000 \
     --env IBM_CLOUD_API_KEY=<key> \
     --env WATSONX_PROJECT_ID=<id> \
     --env WATSONX_URL=https://us-south.ml.cloud.ibm.com
   ```

### Option B — Python buildpack (no Docker needed)

```bash
ibmcloud ce application create \
  --name daily-aqi-agent \
  --build-source . \
  --strategy buildpacks \
  --port 5000
```

### Dockerfile (optional — create in project root)
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python", "app.py"]
```

---

## Extending the App

| Goal | Where to change |
|------|----------------|
| Add a new Granite model | `agents.py` → `_call_granite()` model_id |
| Add more knowledge | Append sections to `data/aqi_guidelines.md` |
| Add live AQI API | `app.py` → `analyze()` route, fetch from AQICN/OpenWeatherMap using `AQI_API_KEY` |
| Add more cities | `app.py` → `SAMPLE_CITIES` dict |
| Add NO₂ / O₃ pollutants | Extend payload schema in `app.py` + `agents.py` |
| Upgrade to vector RAG | Install `sentence-transformers` — `rag_engine.py` auto-upgrades |

---

## Disclaimer

This application provides **general public health information** compiled from published environmental agency guidelines. It is **not medical advice**. Always consult a qualified healthcare professional for personal health decisions.

---

*Built for IBM watsonx.ai Hackathon — Problem Statement #15: The Daily Air Quality Action Agent*
