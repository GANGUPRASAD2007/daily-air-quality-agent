"""
agents.py — Four-step multi-agent pipeline for the Daily Air Quality Action Agent.

Each agent uses IBM watsonx.ai Granite models when credentials are configured,
and falls back to a deterministic rule-grounded response otherwise.
"""

import os
from typing import Any, Dict, Optional
from rag_engine import retrieve_context

# ---------------------------------------------------------------------------
# watsonx.ai client (lazy initialisation)
# ---------------------------------------------------------------------------
_wx_client = None


def _get_watsonx_client():
    global _wx_client
    if _wx_client is not None:
        return _wx_client

    api_key = os.getenv("IBM_CLOUD_API_KEY", "")
    project_id = os.getenv("WATSONX_PROJECT_ID", "")
    url = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")

    if not api_key or not project_id:
        return None

    try:
        from ibm_watsonx_ai import APIClient, Credentials
        from ibm_watsonx_ai.foundation_models import ModelInference

        credentials = Credentials(url=url, api_key=api_key)
        _wx_client = {
            "client": APIClient(credentials),
            "project_id": project_id,
            "url": url,
        }
        print("[Agents] watsonx.ai client initialised.")
        return _wx_client
    except ImportError:
        print("[Agents] ibm-watsonx-ai not installed — running in offline fallback mode.")
        return None
    except Exception as exc:
        print(f"[Agents] watsonx.ai init failed: {exc} — using fallback mode.")
        return None


def _call_granite(prompt: str, max_tokens: int = 600) -> str:
    """Call Granite-13b-chat via watsonx.ai; return raw text response."""
    wx = _get_watsonx_client()
    if wx is None:
        return ""

    try:
        from ibm_watsonx_ai.foundation_models import ModelInference
        from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams
        from ibm_watsonx_ai import Credentials

        credentials = Credentials(
            url=wx["url"],
            api_key=os.getenv("IBM_CLOUD_API_KEY"),
        )
        model = ModelInference(
            model_id="ibm/granite-13b-chat-v2",
            credentials=credentials,
            project_id=wx["project_id"],
            params={
                GenParams.MAX_NEW_TOKENS: max_tokens,
                GenParams.TEMPERATURE: 0.3,
                GenParams.REPETITION_PENALTY: 1.1,
            },
        )
        result = model.generate_text(prompt=prompt)
        return result.strip()
    except Exception as exc:
        print(f"[Agents] Granite call failed: {exc}")
        return ""


# ---------------------------------------------------------------------------
# Helper: AQI category
# ---------------------------------------------------------------------------
def _aqi_category(aqi: int) -> Dict[str, Any]:
    if aqi <= 50:
        return {"label": "Good", "colour": "#00e400", "severity": 1}
    if aqi <= 100:
        return {"label": "Moderate", "colour": "#ffff00", "severity": 2}
    if aqi <= 150:
        return {"label": "Unhealthy for Sensitive Groups", "colour": "#ff7e00", "severity": 3}
    if aqi <= 200:
        return {"label": "Unhealthy", "colour": "#ff0000", "severity": 4}
    if aqi <= 300:
        return {"label": "Very Unhealthy", "colour": "#8f3f97", "severity": 5}
    return {"label": "Hazardous", "colour": "#7e0023", "severity": 6}


def _pm25_risk(pm25: float) -> str:
    if pm25 <= 12:
        return "Low"
    if pm25 <= 35.4:
        return "Moderate"
    if pm25 <= 55.4:
        return "Unhealthy for Sensitive Groups"
    if pm25 <= 150.4:
        return "Unhealthy"
    if pm25 <= 250.4:
        return "Very Unhealthy"
    return "Hazardous"


# ---------------------------------------------------------------------------
# Agent 1: AQI Data Agent
# ---------------------------------------------------------------------------
def run_aqi_data_agent(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Interprets AQI / pollutant readings and retrieves RAG-grounded guidance.
    """
    aqi: int = params.get("aqi", 0)
    pm25: float = params.get("pm25", 0.0)
    location: str = params.get("location", "your city")
    category = _aqi_category(aqi)

    # RAG retrieval
    rag_query = f"AQI {aqi} PM2.5 {pm25} recommendations precautions"
    rag_context = retrieve_context(rag_query, top_k=4)

    # Granite prompt
    prompt = f"""You are an air quality data analyst. Interpret the following readings for {location}:
- AQI: {aqi} ({category['label']})
- PM2.5: {pm25} µg/m³ (risk: {_pm25_risk(pm25)})

Use this reference guideline context:
{rag_context}

Provide:
1. A plain-language interpretation of these readings (2–3 sentences).
2. The main pollutants of concern and their immediate health implications.
3. Key precautionary actions for today, grounded in the guidelines above.

Keep your response concise, factual, and non-alarmist. Do not give personal medical advice."""

    granite_response = _call_granite(prompt, max_tokens=400)

    # Deterministic fallback
    if not granite_response:
        granite_response = _fallback_aqi_interpretation(aqi, pm25, category, location)

    return {
        "agent": "AQI Data Agent",
        "aqi": aqi,
        "aqi_category": category,
        "pm25": pm25,
        "pm25_risk": _pm25_risk(pm25),
        "rag_passages_used": 4,
        "analysis": granite_response,
    }


def _fallback_aqi_interpretation(aqi, pm25, category, location):
    sev = category["severity"]
    if sev == 1:
        outdoor = "Outdoor activities are safe for everyone."
        precaution = "No restrictions needed today."
    elif sev == 2:
        outdoor = "Air quality is acceptable; unusually sensitive people may wish to reduce prolonged outdoor exertion."
        precaution = "Sensitive groups: consider limiting long outdoor sessions."
    elif sev == 3:
        outdoor = "Sensitive groups (children, elderly, those with respiratory conditions) should limit prolonged outdoor exertion."
        precaution = "General public is not likely to be affected at this level."
    elif sev == 4:
        outdoor = "Everyone may begin to experience health effects. Limit prolonged outdoor activity."
        precaution = "Wear an N95/FFP2 mask outdoors. Close windows at home."
    elif sev == 5:
        outdoor = "Health alert: everyone may experience serious health effects. Avoid prolonged outdoor exertion."
        precaution = "N95/FFP2 mask required outdoors. Use HEPA air purifier indoors."
    else:
        outdoor = "Hazardous conditions. Everyone should avoid all outdoor exertion."
        precaution = "Stay indoors with windows sealed. Seek medical attention if symptomatic."

    pm25_note = ""
    if pm25 > 35.4:
        pm25_note = f" PM2.5 at {pm25:.1f} µg/m³ exceeds the WHO 24-hour guideline of 15 µg/m³, posing elevated fine-particle inhalation risk."

    return (
        f"The current AQI for {location} is {aqi}, classified as '{category['label']}'.{pm25_note} "
        f"{outdoor} {precaution}"
    )


# ---------------------------------------------------------------------------
# Agent 2: Forecasting Agent
# ---------------------------------------------------------------------------
def run_forecasting_agent(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Analyses multi-day AQI forecast to flag risk windows and optimal timing.
    """
    forecast: list = params.get("forecast", [])
    location: str = params.get("location", "your city")
    forecast_days: int = params.get("forecast_days", 3)

    # Determine worst day
    worst_day = max(forecast, key=lambda d: d.get("aqi", 0)) if forecast else {}
    worst_aqi = worst_day.get("aqi", 0)
    worst_label = worst_day.get("date", "Day 1")

    # Forecast risk level
    if worst_aqi <= 100:
        risk_level = "Low"
        risk_summary = "Air quality is expected to remain acceptable over the forecast window."
    elif worst_aqi <= 150:
        risk_level = "Moderate"
        risk_summary = "AQI may exceed 100 on one or more days. Sensitive groups should plan indoor alternatives."
    elif worst_aqi <= 200:
        risk_level = "High"
        risk_summary = "AQI is projected to reach Unhealthy levels. Consider staggering outdoor activities to morning or post-rainfall hours."
    else:
        risk_level = "Very High"
        risk_summary = "Hazardous AQI conditions are forecast. Avoid outdoor exposure. Stock masks and medications."

    rag_query = f"multi-day forecast AQI {worst_aqi} risk planning commute timing"
    rag_context = retrieve_context(rag_query, top_k=3)

    prompt = f"""You are an air quality forecasting specialist for {location}.

{forecast_days}-day AQI forecast:
{_format_forecast(forecast)}

Worst projected AQI: {worst_aqi} on {worst_label}.

Reference guidelines:
{rag_context}

Provide:
1. A forecast risk summary (2–3 sentences).
2. The best times of day to schedule outdoor activities this week.
3. Any specific days to avoid outdoor events, and why.

Be concise and actionable. Do not give personal medical advice."""

    granite_response = _call_granite(prompt, max_tokens=350)
    if not granite_response:
        granite_response = risk_summary + " " + _fallback_timing_advice(worst_aqi)

    return {
        "agent": "Forecasting Agent",
        "forecast": forecast,
        "worst_aqi": worst_aqi,
        "worst_day": worst_label,
        "risk_level": risk_level,
        "risk_summary": risk_summary,
        "forecast_analysis": granite_response,
    }


def _format_forecast(forecast: list) -> str:
    if not forecast:
        return "No forecast data available."
    lines = []
    for d in forecast:
        lines.append(f"  {d.get('date','?')}: AQI {d.get('aqi','?')} ({d.get('category','?')})")
    return "\n".join(lines)


def _fallback_timing_advice(worst_aqi: int) -> str:
    if worst_aqi <= 100:
        return "Any time of day is suitable for outdoor activity."
    if worst_aqi <= 150:
        return "Prefer outdoor activities between 10 AM – 3 PM and after rainfall. Avoid early morning rush-hour (8–10 AM) and evening peak (6–8 PM)."
    if worst_aqi <= 200:
        return "Schedule outdoor errands early morning (before 8 AM) or late night when pollution typically dips. Avoid midday cooking fumes and traffic peaks."
    return "Avoid all outdoor activity when AQI is forecast above 200. Plan indoor alternatives for the entire affected window."


# ---------------------------------------------------------------------------
# Agent 3: Health Advisory Agent
# ---------------------------------------------------------------------------
def run_health_advisory_agent(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generates personalised daily health actions based on user profile and AQI.
    """
    aqi: int = params.get("aqi", 0)
    pm25: float = params.get("pm25", 0.0)
    age_group: str = params.get("age_group", "adult")
    health_sensitivity: str = params.get("health_sensitivity", "none")
    activity_plan: str = params.get("activity_plan", "general commute")
    location: str = params.get("location", "your city")
    category = _aqi_category(aqi)

    rag_query = f"{age_group} {health_sensitivity} AQI {aqi} outdoor exercise mask recommendations"
    rag_context = retrieve_context(rag_query, top_k=4)

    prompt = f"""You are a public health advisor providing personalised air quality guidance.

User profile:
- Age group: {age_group}
- Health sensitivity: {health_sensitivity}
- Planned activities today: {activity_plan}
- Location: {location}
- Current AQI: {aqi} ({category['label']})
- PM2.5: {pm25} µg/m³

Reference guidelines:
{rag_context}

Provide a personalised daily action plan with:
1. Morning routine adjustments (commute, exercise, windows).
2. Mask and protection recommendations specific to this profile.
3. Medication / precautionary items to keep accessible (if relevant).
4. Evening/indoor recommendations.

IMPORTANT: End with this exact disclaimer: "⚠️ This is informational guidance only and is NOT a substitute for professional medical advice."

Keep the tone supportive, practical, and non-alarmist."""

    granite_response = _call_granite(prompt, max_tokens=500)
    if not granite_response:
        granite_response = _fallback_health_advice(aqi, pm25, age_group, health_sensitivity, activity_plan, category)

    return {
        "agent": "Health Advisory Agent",
        "age_group": age_group,
        "health_sensitivity": health_sensitivity,
        "activity_plan": activity_plan,
        "aqi": aqi,
        "personalised_advice": granite_response,
        "disclaimer": "⚠️ This is informational guidance only and is NOT a substitute for professional medical advice.",
    }


def _fallback_health_advice(aqi, pm25, age_group, sensitivity, plan, category):
    sev = category["severity"]
    is_sensitive = sensitivity.lower() not in ("none", "healthy", "")
    is_child_elderly = age_group.lower() in ("child", "children", "elderly", "senior", "65+")
    high_risk = is_sensitive or is_child_elderly

    mask = ""
    if sev >= 4 or (sev >= 3 and high_risk):
        mask = " Wear an N95/FFP2 mask for any outdoor exposure."
    elif sev == 3:
        mask = " N95/FFP2 mask recommended if outdoors for more than 30 minutes."

    exercise = ""
    if sev >= 5:
        exercise = " Cancel all outdoor exercise; move activity indoors."
    elif sev == 4:
        exercise = " Exercise indoors only today."
    elif sev == 3 and high_risk:
        exercise = " Limit outdoor exercise to under 30 minutes at low intensity."
    elif sev <= 2:
        exercise = " Outdoor exercise is generally safe; reduce duration if you notice irritation."

    windows = "Keep windows open for ventilation." if sev <= 2 else "Keep windows closed; run indoor air purifier if available."

    med_note = ""
    if sensitivity.lower() in ("asthma", "copd", "respiratory", "cardiovascular", "heart"):
        med_note = " Keep your rescue inhaler and any prescribed medications easily accessible today."

    return (
        f"**{age_group.capitalize()} daily guidance for AQI {aqi} ({category['label']}):**\n\n"
        f"Morning: {windows}{mask}\n"
        f"Activity: {exercise}\n"
        f"Planned activity '{plan}': {'proceed with precautions noted above' if sev <= 3 else 'consider postponing or moving indoors'}.\n"
        f"{med_note}\n\n"
        "⚠️ This is informational guidance only and is NOT a substitute for professional medical advice."
    )


# ---------------------------------------------------------------------------
# Agent 4: Community Action Agent
# ---------------------------------------------------------------------------
def run_community_action_agent(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Suggests neighbourhood / civic actions and policy takeaways.
    """
    aqi: int = params.get("aqi", 0)
    location: str = params.get("location", "your city")
    forecast_risk: str = params.get("forecast_risk", "Low")
    category = _aqi_category(aqi)

    rag_query = "community carpooling dust reduction waste burning policy advocacy civic actions"
    rag_context = retrieve_context(rag_query, top_k=4)

    prompt = f"""You are a community environmental advisor for {location}.

Current air quality: AQI {aqi} ({category['label']}), forecast risk: {forecast_risk}.

Reference guidelines:
{rag_context}

Provide a community action brief with:
1. Immediate neighbourhood actions residents can take today (transport, burning, dust).
2. Civic and policy actions to advocate for or participate in this week.
3. A concise message residents could share on community boards or social media.

Keep each section to 3–4 bullet points. Be constructive and empowering."""

    granite_response = _call_granite(prompt, max_tokens=450)
    if not granite_response:
        granite_response = _fallback_community_actions(aqi, forecast_risk, location, category)

    return {
        "agent": "Community Action Agent",
        "aqi": aqi,
        "forecast_risk": forecast_risk,
        "community_actions": granite_response,
    }


def _fallback_community_actions(aqi, forecast_risk, location, category):
    sev = category["severity"]

    transport = [
        "Carpool or use public transport to reduce vehicle emissions.",
        "Avoid idling your engine for more than 30 seconds.",
        "Consider cycling or walking on low-AQI days.",
    ]
    if sev >= 4:
        transport.append("Stagger commutes to avoid 8–10 AM and 6–8 PM peak traffic windows.")

    burning = [
        "Do not burn crop residue, garden waste, or household garbage.",
        "Report any open burning to local environmental authorities.",
        "Compost organic waste as an alternative to burning.",
    ]
    if sev >= 3:
        burning.append("Postpone any planned backyard burning or bonfires until AQI improves.")

    policy = [
        "Monitor your local government's AQI bulletins and emergency advisories.",
        "Participate in public comment periods on environmental regulations.",
        "Support urban greening: tree-planting, green rooftops, and park corridors.",
        "Encourage schools and workplaces to share AQI awareness resources.",
    ]

    social_message = (
        f"🌬️ Air quality in {location} is currently {category['label']} (AQI {aqi}). "
        f"Let's act together: carpool, avoid burning waste, and check on elderly neighbours. "
        f"Forecast risk this week: {forecast_risk}. Stay informed. #CleanAir #AQI"
    )

    return (
        "**Immediate Neighbourhood Actions:**\n"
        + "\n".join(f"• {t}" for t in transport + burning[:2])
        + "\n\n**Civic & Policy Actions:**\n"
        + "\n".join(f"• {p}" for p in policy)
        + f"\n\n**Community Message:**\n{social_message}"
    )


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------
def run_all_agents(params: Dict[str, Any]) -> Dict[str, Any]:
    """Run all four agents and return their combined output."""
    aqi_result = run_aqi_data_agent(params)
    forecast_result = run_forecasting_agent(params)

    # Pass forecast risk into health and community agents
    forecast_risk = forecast_result.get("risk_level", "Low")
    health_params = {**params, "forecast_risk": forecast_risk}
    health_result = run_health_advisory_agent(health_params)
    community_result = run_community_action_agent({**params, "forecast_risk": forecast_risk})

    return {
        "aqi_agent": aqi_result,
        "forecast_agent": forecast_result,
        "health_agent": health_result,
        "community_agent": community_result,
    }
