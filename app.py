"""
app.py — Flask application for the Daily Air Quality Action Agent.
"""

import os
import json
import datetime
import requests
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from agents import run_all_agents

load_dotenv()

app = Flask(__name__)

JAVA_SERVICE_URL = os.getenv("JAVA_SERVICE_URL", "http://localhost:8080")

# ---------------------------------------------------------------------------
# Sample city data (works fully offline / without an AQI API key)
# ---------------------------------------------------------------------------
SAMPLE_CITIES = {
    "Delhi": {
        "aqi": 187,
        "pm25": 92.4,
        "pm10": 210.0,
        "forecast": [
            {"date": "Today", "aqi": 187, "category": "Unhealthy"},
            {"date": "Tomorrow", "aqi": 203, "category": "Very Unhealthy"},
            {"date": "Day 3", "aqi": 165, "category": "Unhealthy"},
        ],
    },
    "Mumbai": {
        "aqi": 112,
        "pm25": 38.7,
        "pm10": 88.0,
        "forecast": [
            {"date": "Today", "aqi": 112, "category": "Unhealthy for SG"},
            {"date": "Tomorrow", "aqi": 98, "category": "Moderate"},
            {"date": "Day 3", "aqi": 85, "category": "Moderate"},
        ],
    },
    "Bengaluru": {
        "aqi": 74,
        "pm25": 18.2,
        "pm10": 42.0,
        "forecast": [
            {"date": "Today", "aqi": 74, "category": "Moderate"},
            {"date": "Tomorrow", "aqi": 68, "category": "Moderate"},
            {"date": "Day 3", "aqi": 55, "category": "Moderate"},
        ],
    },
    "Hyderabad": {
        "aqi": 95,
        "pm25": 28.5,
        "pm10": 67.0,
        "forecast": [
            {"date": "Today", "aqi": 95, "category": "Moderate"},
            {"date": "Tomorrow", "aqi": 110, "category": "Unhealthy for SG"},
            {"date": "Day 3", "aqi": 103, "category": "Unhealthy for SG"},
        ],
    },
    "Chennai": {
        "aqi": 62,
        "pm25": 14.1,
        "pm10": 38.5,
        "forecast": [
            {"date": "Today", "aqi": 62, "category": "Moderate"},
            {"date": "Tomorrow", "aqi": 58, "category": "Moderate"},
            {"date": "Day 3", "aqi": 47, "category": "Good"},
        ],
    },
    "Kolkata": {
        "aqi": 155,
        "pm25": 68.9,
        "pm10": 142.0,
        "forecast": [
            {"date": "Today", "aqi": 155, "category": "Unhealthy"},
            {"date": "Tomorrow", "aqi": 148, "category": "Unhealthy for SG"},
            {"date": "Day 3", "aqi": 162, "category": "Unhealthy"},
        ],
    },
    "New York": {
        "aqi": 42,
        "pm25": 8.3,
        "pm10": 22.0,
        "forecast": [
            {"date": "Today", "aqi": 42, "category": "Good"},
            {"date": "Tomorrow", "aqi": 51, "category": "Moderate"},
            {"date": "Day 3", "aqi": 48, "category": "Good"},
        ],
    },
    "Beijing": {
        "aqi": 221,
        "pm25": 142.0,
        "pm10": 290.0,
        "forecast": [
            {"date": "Today", "aqi": 221, "category": "Very Unhealthy"},
            {"date": "Tomorrow", "aqi": 248, "category": "Very Unhealthy"},
            {"date": "Day 3", "aqi": 196, "category": "Unhealthy"},
        ],
    },
}


# ---------------------------------------------------------------------------
# Java alert service helper
# ---------------------------------------------------------------------------
def _call_java_alert_service(aqi: int, pm25: float, forecast: list) -> dict:
    """
    Optionally enrich results with the Java alert microservice.
    Returns empty dict if the service is not running.
    """
    try:
        payload = {"aqi": aqi, "pm25": pm25, "forecast": forecast}
        resp = requests.post(
            f"{JAVA_SERVICE_URL}/evaluate",
            json=payload,
            timeout=3,
        )
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return {}


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "Daily AQI Action Agent", "timestamp": datetime.datetime.utcnow().isoformat()})


@app.route("/api/sample-cities")
def sample_cities():
    """Return sample AQI city data so the frontend works out of the box."""
    return jsonify({"cities": list(SAMPLE_CITIES.keys()), "data": SAMPLE_CITIES})


@app.route("/api/analyze", methods=["POST"])
def analyze():
    body = request.get_json(force=True) or {}

    location: str = body.get("location", "Unknown City")
    forecast_days: int = int(body.get("forecast_days", 3))
    age_group: str = body.get("age_group", "adult")
    health_sensitivity: str = body.get("health_sensitivity", "none")
    activity_plan: str = body.get("activity_plan", "general commute and work")

    # Resolve AQI data: use provided values OR look up sample city
    city_data = SAMPLE_CITIES.get(location, {})
    aqi: int = int(body.get("aqi") or city_data.get("aqi", 50))
    pm25: float = float(body.get("pm25") or city_data.get("pm25", 10.0))
    pm10: float = float(body.get("pm10") or city_data.get("pm10", 25.0))
    forecast: list = body.get("forecast") or city_data.get("forecast", _default_forecast(aqi, forecast_days))

    params = {
        "location": location,
        "aqi": aqi,
        "pm25": pm25,
        "pm10": pm10,
        "forecast": forecast[:forecast_days],
        "forecast_days": forecast_days,
        "age_group": age_group,
        "health_sensitivity": health_sensitivity,
        "activity_plan": activity_plan,
    }

    # Run multi-agent pipeline
    agent_results = run_all_agents(params)

    # Optional Java service enrichment
    java_alerts = _call_java_alert_service(aqi, pm25, forecast[:forecast_days])

    return jsonify({
        "success": True,
        "location": location,
        "aqi": aqi,
        "pm25": pm25,
        "pm10": pm10,
        "forecast": forecast[:forecast_days],
        "agents": agent_results,
        "java_alerts": java_alerts,
        "generated_at": datetime.datetime.utcnow().isoformat(),
    })


def _default_forecast(base_aqi: int, days: int) -> list:
    """Generate a simple ±10% synthetic forecast when no data is available."""
    import random
    forecast = []
    today = datetime.date.today()
    for i in range(days):
        day_aqi = max(0, base_aqi + random.randint(-15, 15))
        forecast.append({
            "date": (today + datetime.timedelta(days=i)).strftime("%b %d") if i > 0 else "Today",
            "aqi": day_aqi,
            "category": _aqi_label(day_aqi),
        })
    return forecast


def _aqi_label(aqi: int) -> str:
    if aqi <= 50:
        return "Good"
    if aqi <= 100:
        return "Moderate"
    if aqi <= 150:
        return "Unhealthy for SG"
    if aqi <= 200:
        return "Unhealthy"
    if aqi <= 300:
        return "Very Unhealthy"
    return "Hazardous"


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    print(f"[App] Starting Daily AQI Action Agent on port {port}")
    app.run(host="0.0.0.0", port=port, debug=debug)
