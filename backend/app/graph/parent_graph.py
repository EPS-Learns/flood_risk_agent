from datetime import datetime
from typing import Dict, Any
import json

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from langchain_google_genai import ChatGoogleGenerativeAI
from app.core.config import settings

from app.graph.state import AgentState
from app.graph.flood_risk.subgraph import build_flood_risk_graph
from app.graph.response.subgraph import build_response_graph
from app.graph.utils import traced


_orchestrator_llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite-preview",
    google_api_key=settings.GEMINI_API_KEY,
)

_flood_graph = build_flood_risk_graph()
_response_graph = build_response_graph()


def _normalize_llm_text(content: Any) -> str:
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict) and "text" in part:
                parts.append(part["text"])
            elif isinstance(part, str):
                parts.append(part)
        return "\n".join(parts).strip()
    return str(content).strip()


def _parse_orchestrator_json(txt: str) -> Dict[str, Any]:
    txt = txt.strip()

    if txt.startswith("```"):
        txt = txt.strip("`")
        if "\n" in txt:
            first_line, rest = txt.split("\n", 1)
            if first_line.strip().lower() in ("json", "js"):
                txt = rest.strip()

    try:
        return json.loads(txt)
    except Exception:
        return {
            "lat": None,
            "lon": None,
            "date": None,
            "intent": "generalchat",
            "has_location": False,
            "has_date": False,
            "needs_prediction": False,
        }


@traced("orchestrator")
def orchestrator_node(state: AgentState) -> Dict[str, Any]:
    messages = state.get("messages") or []
    if not messages:
        return {
            "intent": "generalchat",
            "lat": state.get("lat"),
            "lon": state.get("lon"),
            "date": state.get("date"),
        }

    last_message = messages[-1]
    if isinstance(last_message, dict):
        last_message = last_message.get("content", "")
    last_message = str(last_message)

    prompt = f"""
You are an orchestrator for a flood-risk chat assistant.

Return JSON only. No markdown. No explanation.

Schema:
{{
  "lat": float or null,
  "lon": float or null,
  "date": "YYYY-MM-DD" or null,
  "intent": "newquery" | "clarification" | "reportrequest" | "generalchat" | "outofscope",
  "has_location": true | false,
  "has_date": true | false,
  "needs_prediction": true | false
}}

Rules:
- "newquery" = the user is asking for a new flood-risk prediction
- "clarification" = a follow-up about previous prediction results, or an incomplete risk request
- "reportrequest" = asks for a report/pdf/download/share/export
- "generalchat" = greetings, thanks, and general conversational turns
- "outofscope" = unrelated topic
- Extract coordinates if explicitly provided
- Extract a clear date if possible
- Set needs_prediction = true only for fresh flood-risk calculation requests

User message:
{last_message}
""".strip()

    response = _orchestrator_llm.invoke(prompt)
    parsed = _parse_orchestrator_json(_normalize_llm_text(response.content))

    lat = parsed.get("lat", state.get("lat"))
    lon = parsed.get("lon", state.get("lon"))
    date = parsed.get("date", state.get("date"))
    intent = parsed.get("intent") or "generalchat"
    needs_prediction = bool(parsed.get("needs_prediction", False))

    if intent == "newquery" and (lat is None or lon is None or date is None):
        intent = "clarification"
        needs_prediction = False

    return {
        "lat": lat,
        "lon": lon,
        "date": date,
        "intent": intent,
        "needs_prediction": needs_prediction,
    }


@traced("flood_risk_parent")
def flood_risk_node(state: AgentState) -> Dict[str, Any]:
    lat = state.get("lat")
    lon = state.get("lon")
    date_str = state.get("date")

    if lat is None or lon is None or date_str is None:
        return {
            "chat_response": "I need latitude, longitude, and date before I can calculate flood risk.",
            "predictions": state.get("predictions"),
            "feature_importance": state.get("feature_importance"),
        }

    year = datetime.fromisoformat(date_str).year
    scenarios = ["historical"] if year <= 2014 else ["ssp245", "ssp585"]

    result = _flood_graph.invoke(
        {
            "lat": lat,
            "lon": lon,
            "date": date_str,
            "scenarios_to_run": scenarios,
            "static_features": None,
            "cmip6_hist": None,
            "cmip6_ssp245": None,
            "cmip6_ssp585": None,
            "predictions": None,
            "feature_importance": None,
        }
    )

    return {
        "predictions": result.get("predictions"),
        "feature_importance": result.get("feature_importance"),
    }


@traced("response_parent")
def response_node(state: AgentState) -> Dict[str, Any]:
    result = _response_graph.invoke(
        {
            "messages": state.get("messages") or [],
            "intent": state.get("intent") or "generalchat",
            "predictions": state.get("predictions"),
            "feature_importance": state.get("feature_importance"),
            "thread_id": state.get("thread_id", "default"),
            "run_id": state.get("run_id") or state.get("thread_id", "default"),
            "lat": state.get("lat"),
            "lon": state.get("lon"),
            "date": state.get("date"),
            "chat_response": state.get("chat_response"),
            "pdf_data": None,
            "pdf_url": None,
            "pdf_download_name": None,
        }
    )

    chat_text = _normalize_llm_text(result.get("chat_response"))

    return {
        "chat_response": chat_text,
        "pdf_url": result.get("pdf_url"),
    }


def route_intent(state: AgentState) -> str:
    intent = state.get("intent")
    needs_prediction = state.get("needs_prediction", False)

    if intent == "newquery" and needs_prediction:
        return "flood_risk"

    return "response"


def build_parent_graph():
    builder = StateGraph(AgentState)

    builder.add_node("orchestrator", orchestrator_node)
    builder.add_node("flood_risk", flood_risk_node)
    builder.add_node("response", response_node)

    builder.add_edge(START, "orchestrator")
    builder.add_conditional_edges(
        "orchestrator",
        route_intent,
        {
            "flood_risk": "flood_risk",
            "response": "response",
        },
    )

    builder.add_edge("flood_risk", "response")
    builder.add_edge("response", END)

    return builder.compile(checkpointer=MemorySaver())


app_graph = build_parent_graph()









#working on 19th May 2 pm
# import json
# import re
# from datetime import datetime
# from typing import Dict, Any, Optional

# import dateparser
# from geopy.exc import GeocoderServiceError, GeocoderTimedOut
# from geopy.geocoders import Nominatim
# from langchain_google_genai import ChatGoogleGenerativeAI
# from langgraph.checkpoint.memory import MemorySaver
# from langgraph.graph import END, START, StateGraph

# from app.core.config import settings
# from app.graph.flood_risk.subgraph import build_flood_risk_graph
# from app.graph.response.subgraph import build_response_graph
# from app.graph.state import AgentState
# from app.graph.utils import traced


# _orchestrator_llm = ChatGoogleGenerativeAI(
#     model="gemini-3.1-flash-lite-preview",
#     google_api_key=settings.GEMINI_API_KEY,
# )

# _geolocator = Nominatim(user_agent="flood-risk-agent")

# _flood_graph = build_flood_risk_graph()
# _response_graph = build_response_graph()


# def _normalize_llm_text(content: Any) -> str:
#     if isinstance(content, list):
#         parts = []
#         for part in content:
#             if isinstance(part, dict) and "text" in part:
#                 parts.append(part["text"])
#             elif isinstance(part, str):
#                 parts.append(part)
#         return "\n".join(parts).strip()
#     return str(content).strip()


# def _normalize_message(msg: Any) -> str:
#     if isinstance(msg, dict):
#         return str(msg.get("content", "")).strip()
#     return str(msg).strip()


# def _parse_json_safely(txt: str) -> Dict[str, Any]:
#     txt = txt.strip()

#     if txt.startswith("```"):
#         txt = txt.strip("`")
#         if "\n" in txt:
#             first_line, rest = txt.split("\n", 1)
#             if first_line.strip().lower() in ("json", "js"):
#                 txt = rest.strip()

#     try:
#         return json.loads(txt)
#     except Exception:
#         return {}


# def _safe_geocode(place: str) -> Optional[Dict[str, Any]]:
#     if not place or not place.strip():
#         return None

#     try:
#         location = _geolocator.geocode(place, exactly_one=True, timeout=10)
#         if not location:
#             return None
#         return {
#             "lat": float(location.latitude),
#             "lon": float(location.longitude),
#             "resolved_name": location.address,
#         }
#     except (GeocoderServiceError, GeocoderTimedOut, ValueError):
#         return None


# def _normalize_partial_date(raw: Optional[str]) -> tuple[Optional[str], Optional[str]]:
#     if not raw or not raw.strip():
#         return None, None

#     text = raw.strip()

#     dt = dateparser.parse(
#         text,
#         settings={
#             "PREFER_DATES_FROM": "future",
#             "STRICT_PARSING": False,
#         },
#     )
#     if not dt:
#         return None, None

#     has_day = bool(re.search(r"\b([0-2]?\d|3)(st|nd|rd|th)?\b", text, re.IGNORECASE))
#     has_month_name = bool(
#         re.search(
#             r"\b(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\b",
#             text,
#             re.IGNORECASE,
#         )
#     )
#     has_year = bool(re.search(r"\b(19|20|21)\d{2}\b", text))

#     if has_day and has_month_name and has_year:
#         return dt.strftime("%Y-%m-%d"), None

#     if has_month_name and has_year and not has_day:
#         return datetime(dt.year, dt.month, 15).strftime("%Y-%m-%d"), \
#             "I assumed the 15th because you gave a month and year, not a specific day."

#     if has_year and not has_month_name and not has_day:
#         return datetime(dt.year, 6, 1).strftime("%Y-%m-%d"), \
#             "I assumed June 1 because you gave only a year."

#     return dt.strftime("%Y-%m-%d"), None


# @traced("orchestrator")
# def orchestrator_node(state: AgentState) -> Dict[str, Any]:
#     messages = state.get("messages") or []

#     existing_lat = state.get("lat")
#     existing_lon = state.get("lon")
#     existing_date = state.get("date")
#     existing_location_query = state.get("location_query")
#     existing_resolved_name = state.get("resolved_location_name")
#     existing_note = state.get("date_resolution_note")

#     if not messages:
#         return {
#             "intent": "generalchat",
#             "needs_prediction": False,
#             "lat": existing_lat,
#             "lon": existing_lon,
#             "date": existing_date,
#             "location_query": existing_location_query,
#             "resolved_location_name": existing_resolved_name,
#             "date_resolution_note": existing_note,
#         }

#     user_msg = _normalize_message(messages[-1])

#     prompt = f"""
# You are an orchestrator for a flood-risk chat assistant.

# Return JSON only. No markdown. No explanation.

# Schema:
# {{
#   "lat": float or null,
#   "lon": float or null,
#   "raw_date_text": string or null,
#   "location_query": string or null,
#   "intent": "newquery" | "clarification" | "reportrequest" | "generalchat" | "outofscope",
#   "needs_prediction": true | false
# }}

# Rules:
# - "newquery" = user wants a fresh flood-risk assessment.
# - "clarification" = user gives missing details, asks follow-up questions, or adds one missing field.
# - "reportrequest" = user asks for pdf/report/download/export.
# - "generalchat" = greeting, thanks, hello, capabilities question.
# - "outofscope" = unrelated topic.
# - Extract explicit coordinates if present.
# - Extract raw_date_text if the user gives any date, month+year, or year-only text.
# - Extract location_query for city names, landmarks, or addresses.
# - If the user is clearly trying to get a flood-risk assessment, set needs_prediction=true even if some fields are missing.
# - A message like "2030" after a location should usually be clarification with raw_date_text set.
# - A message like "Vijayawada" after greeting should usually be clarification with location_query set.

# User message:
# {user_msg}
# """.strip()

#     response = _orchestrator_llm.invoke(prompt)
#     parsed = _parse_json_safely(_normalize_llm_text(response.content))

#     lat = parsed.get("lat")
#     lon = parsed.get("lon")
#     location_query = parsed.get("location_query")
#     raw_date_text = parsed.get("raw_date_text")
#     intent = parsed.get("intent") or "generalchat"
#     needs_prediction = bool(parsed.get("needs_prediction", False))

#     normalized_date, note = _normalize_partial_date(raw_date_text)

#     if lat is None:
#         lat = existing_lat
#     if lon is None:
#         lon = existing_lon
#     if not location_query:
#         location_query = existing_location_query
#     if normalized_date is None:
#         normalized_date = existing_date
#     if note is None:
#         note = existing_note

#     resolved_location_name = existing_resolved_name

#     if (lat is None or lon is None) and location_query:
#         geo = _safe_geocode(location_query)
#         if geo:
#             lat = geo["lat"]
#             lon = geo["lon"]
#             resolved_location_name = geo["resolved_name"]

#     if needs_prediction and (lat is None or lon is None or normalized_date is None):
#         intent = "clarification"

#     return {
#         "lat": lat,
#         "lon": lon,
#         "date": normalized_date,
#         "location_query": location_query,
#         "resolved_location_name": resolved_location_name,
#         "intent": intent,
#         "needs_prediction": needs_prediction,
#         "date_resolution_note": note,
#     }


# @traced("flood_risk_parent")
# def flood_risk_node(state: AgentState) -> Dict[str, Any]:
#     lat = state.get("lat")
#     lon = state.get("lon")
#     date_str = state.get("date")

#     if lat is None or lon is None or date_str is None:
#         return {
#             "chat_response": "I still need both a location and a date before I can calculate flood risk."
#         }

#     year = datetime.fromisoformat(date_str).year
#     scenarios = ["historical"] if year <= 2014 else ["ssp245", "ssp585"]

#     result = _flood_graph.invoke(
#         {
#             "lat": lat,
#             "lon": lon,
#             "date": date_str,
#             "scenarios_to_run": scenarios,
#             "static_features": None,
#             "cmip6_hist": None,
#             "cmip6_ssp245": None,
#             "cmip6_ssp585": None,
#             "predictions": None,
#             "feature_importance": None,
#         }
#     )

#     return {
#         "predictions": result.get("predictions"),
#         "feature_importance": result.get("feature_importance"),
#     }


# @traced("response_parent")
# def response_node(state: AgentState) -> Dict[str, Any]:
#     result = _response_graph.invoke(
#     {
#         "messages": state.get("messages") or [],
#         "intent": state.get("intent"),
#         "predictions": state.get("predictions"),
#         "feature_importance": state.get("feature_importance"),
#         "thread_id": state.get("thread_id", "default"),
#         "run_id": state.get("run_id") or state.get("thread_id", "default"),
#         "lat": state.get("lat"),
#         "lon": state.get("lon"),
#         "date": state.get("date"),
#         "chat_response": None,
#         "pdf_data": None,
#         "pdf_url": None,
#     }
# )

#     return {
#         "chat_response": _normalize_llm_text(result.get("chat_response")),
#         "pdf_url": result.get("pdf_url"),
#         "pdf_data": result.get("pdf_data"),
#     }


# def route_intent(state: AgentState) -> str:
#     if (
#         state.get("needs_prediction")
#         and state.get("lat") is not None
#         and state.get("lon") is not None
#         and state.get("date") is not None
#     ):
#         return "flood_risk"

#     return "response"


# def build_parent_graph():
#     builder = StateGraph(AgentState)

#     builder.add_node("orchestrator", orchestrator_node)
#     builder.add_node("flood_risk", flood_risk_node)
#     builder.add_node("response", response_node)

#     builder.add_edge(START, "orchestrator")
#     builder.add_conditional_edges(
#         "orchestrator",
#         route_intent,
#         {
#             "flood_risk": "flood_risk",
#             "response": "response",
#         },
#     )

#     builder.add_edge("flood_risk", "response")
#     builder.add_edge("response", END)

#     return builder.compile(checkpointer=MemorySaver())


# app_graph = build_parent_graph()

#working on 19th may 1 pm
# from datetime import datetime
# from typing import Dict, Any, Optional
# import json

# from geopy.geocoders import Nominatim
# from geopy.exc import GeocoderServiceError, GeocoderTimedOut

# from langgraph.graph import StateGraph, START, END
# from langgraph.checkpoint.memory import MemorySaver

# from langchain_google_genai import ChatGoogleGenerativeAI
# from app.core.config import settings

# from app.graph.state import AgentState
# from app.graph.flood_risk.subgraph import build_flood_risk_graph
# from app.graph.response.subgraph import build_response_graph
# from app.graph.utils import traced


# _orchestrator_llm = ChatGoogleGenerativeAI(
#     model="gemini-3.1-flash-lite-preview",
#     google_api_key=settings.GEMINI_API_KEY,
# )

# _geolocator = Nominatim(user_agent="flood-risk-agent")

# _flood_graph = build_flood_risk_graph()
# _response_graph = build_response_graph()


# def _normalize_llm_text(content: Any) -> str:
#     if isinstance(content, list):
#         parts = []
#         for part in content:
#             if isinstance(part, dict) and "text" in part:
#                 parts.append(part["text"])
#             elif isinstance(part, str):
#                 parts.append(part)
#         return "\n".join(parts).strip()
#     return str(content).strip()


# def _normalize_message(msg: Any) -> str:
#     if isinstance(msg, dict):
#         return str(msg.get("content", "")).strip()
#     return str(msg).strip()


# def _parse_json_safely(txt: str) -> Dict[str, Any]:
#     txt = txt.strip()

#     if txt.startswith("```"):
#         txt = txt.strip("`")
#         if "\n" in txt:
#             first_line, rest = txt.split("\n", 1)
#             if first_line.strip().lower() in ("json", "js"):
#                 txt = rest.strip()

#     try:
#         return json.loads(txt)
#     except Exception:
#         return {}


# def _safe_geocode(place: str) -> Optional[Dict[str, Any]]:
#     if not place or not place.strip():
#         return None

#     try:
#         location = _geolocator.geocode(place, exactly_one=True, timeout=10)
#         if not location:
#             return None
#         return {
#             "lat": float(location.latitude),
#             "lon": float(location.longitude),
#             "resolved_name": location.address,
#         }
#     except (GeocoderServiceError, GeocoderTimedOut, ValueError):
#         return None


# @traced("orchestrator")
# def orchestrator_node(state: AgentState) -> Dict[str, Any]:
#     messages = state.get("messages") or []
#     existing_lat = state.get("lat")
#     existing_lon = state.get("lon")
#     existing_date = state.get("date")
#     existing_location_query = state.get("location_query")

#     if not messages:
#         return {
#             "intent": "generalchat",
#             "lat": existing_lat,
#             "lon": existing_lon,
#             "date": existing_date,
#             "location_query": existing_location_query,
#             "needs_prediction": False,
#         }

#     last_message = _normalize_message(messages[-1])

#     prompt = f"""
# You are an orchestrator for a flood-risk chat assistant.

# Return JSON only. No markdown. No explanation.

# Schema:
# {{
#   "lat": float or null,
#   "lon": float or null,
#   "date": "YYYY-MM-DD" or null,
#   "location_query": string or null,
#   "intent": "newquery" | "clarification" | "reportrequest" | "generalchat" | "outofscope",
#   "needs_prediction": true | false
# }}

# Rules:
# - "newquery" means the user wants a fresh flood-risk assessment.
# - "clarification" means follow-up question, incomplete flood-risk request, or extra detail for an existing request.
# - "reportrequest" means PDF/report/download/export request.
# - "generalchat" means greeting, hello, example request, capability question, thanks, casual chat.
# - "outofscope" means unrelated topic.
# - Extract lat/lon only if explicitly present.
# - Extract a date only if the message contains one clearly.
# - Extract location_query when the user mentions a city, landmark, address, or place name, even if coordinates are not given.
# - If the user adds just one missing piece like a date or place, that is usually clarification.
# - Set needs_prediction=true if the user is asking to assess/check/calculate flood risk now, even if some fields are still missing.
# - If the user asks for an example and says "you decide", treat it as a newquery and set location_query if a place is mentioned; otherwise leave location_query null.
# - If the message is only a place name like "Paris" or "Eiffel Tower", set location_query accordingly and intent="clarification".

# User message:
# {last_message}
# """.strip()

#     response = _orchestrator_llm.invoke(prompt)
#     parsed = _parse_json_safely(_normalize_llm_text(response.content))

#     lat = parsed.get("lat")
#     lon = parsed.get("lon")
#     date = parsed.get("date")
#     location_query = parsed.get("location_query")
#     intent = parsed.get("intent") or "generalchat"
#     needs_prediction = bool(parsed.get("needs_prediction", False))

#     if lat is None:
#         lat = existing_lat
#     if lon is None:
#         lon = existing_lon
#     if date is None:
#         date = existing_date
#     if not location_query:
#         location_query = existing_location_query

#     if (lat is None or lon is None) and location_query:
#         geo = _safe_geocode(location_query)
#         if geo:
#             lat = geo["lat"]
#             lon = geo["lon"]
#             location_query = geo["resolved_name"]

#     if intent == "newquery" and not needs_prediction:
#         needs_prediction = True

#     if needs_prediction and (lat is None or lon is None or date is None):
#         intent = "clarification"

#     return {
#         "lat": lat,
#         "lon": lon,
#         "date": date,
#         "location_query": location_query,
#         "intent": intent,
#         "needs_prediction": needs_prediction,
#     }


# @traced("flood_risk_parent")
# def flood_risk_node(state: AgentState) -> Dict[str, Any]:
#     lat = state.get("lat")
#     lon = state.get("lon")
#     date_str = state.get("date")

#     if lat is None or lon is None or date_str is None:
#         return {
#             "chat_response": "I still need a location and date before I can calculate flood risk."
#         }

#     year = datetime.fromisoformat(date_str).year
#     scenarios = ["historical"] if year <= 2014 else ["ssp245", "ssp585"]

#     result = _flood_graph.invoke(
#         {
#             "lat": lat,
#             "lon": lon,
#             "date": date_str,
#             "scenarios_to_run": scenarios,
#             "static_features": None,
#             "cmip6_hist": None,
#             "cmip6_ssp245": None,
#             "cmip6_ssp585": None,
#             "predictions": None,
#             "feature_importance": None,
#         }
#     )

#     return {
#         "predictions": result.get("predictions"),
#         "feature_importance": result.get("feature_importance"),
#     }


# @traced("response_parent")
# def response_node(state: AgentState) -> Dict[str, Any]:
#     result = _response_graph.invoke(
#         {
#             "messages": state.get("messages") or [],
#             "intent": state.get("intent") or "generalchat",
#             "predictions": state.get("predictions"),
#             "feature_importance": state.get("feature_importance"),
#             "thread_id": state.get("thread_id", "default"),
#             "lat": state.get("lat"),
#             "lon": state.get("lon"),
#             "date": state.get("date"),
#             "chat_response": state.get("chat_response"),
#             "pdf_data": None,
#             "pdf_url": None,
#         }
#     )

#     return {
#         "chat_response": _normalize_llm_text(result.get("chat_response")),
#         "pdf_url": result.get("pdf_url"),
#     }


# def route_intent(state: AgentState) -> str:
#     intent = state.get("intent")
#     needs_prediction = state.get("needs_prediction", False)

#     if needs_prediction and intent == "newquery":
#         return "flood_risk"

#     if needs_prediction and intent == "clarification":
#         lat = state.get("lat")
#         lon = state.get("lon")
#         date = state.get("date")
#         if lat is not None and lon is not None and date is not None:
#             return "flood_risk"

#     return "response"


# def build_parent_graph():
#     builder = StateGraph(AgentState)

#     builder.add_node("orchestrator", orchestrator_node)
#     builder.add_node("flood_risk", flood_risk_node)
#     builder.add_node("response", response_node)

#     builder.add_edge(START, "orchestrator")
#     builder.add_conditional_edges(
#         "orchestrator",
#         route_intent,
#         {
#             "flood_risk": "flood_risk",
#             "response": "response",
#         },
#     )
#     builder.add_edge("flood_risk", "response")
#     builder.add_edge("response", END)

#     return builder.compile(checkpointer=MemorySaver())


# app_graph = build_parent_graph()


# import re
# from datetime import datetime
# import dateparser


# def _normalize_partial_date(text: str) -> str | None:
#     if not text or not text.strip():
#         return None

#     raw = text.strip()

#     dt = dateparser.parse(
#         raw,
#         settings={
#             "PREFER_DATES_FROM": "future",
#             "STRICT_PARSING": False,
#         },
#     )
#     if not dt:
#         return None

#     has_day = bool(re.search(r"\b([0-2]?\d|3[01])(st|nd|rd|th)?\b", raw))
#     has_month_name = bool(
#         re.search(
#             r"\b(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\b",
#             raw,
#             re.IGNORECASE,
#         )
#     )
#     has_year = bool(re.search(r"\b(19|20|21)\d{2}\b", raw))

#     if has_day and has_month_name and has_year:
#         return dt.strftime("%Y-%m-%d")

#     if has_month_name and has_year and not has_day:
#         return datetime(dt.year, dt.month, 15).strftime("%Y-%m-%d")

#     if has_year and not has_month_name and not has_day:
#         return datetime(dt.year, 6, 1).strftime("%Y-%m-%d")

#     return dt.strftime("%Y-%m-%d")
#WORKING ON 18th May 1PM
# from datetime import datetime
# from typing import Dict, Any

# from langgraph.graph import StateGraph, START, END  # [web:365][web:399]
# from langgraph.checkpoint.memory import MemorySaver  # [web:421]

# from langchain_google_genai import ChatGoogleGenerativeAI  # [web:422][web:436]
# from app.core.config import settings

# from app.graph.state import AgentState
# from app.graph.flood_risk.subgraph import build_flood_risk_graph
# from app.graph.response.subgraph import build_response_graph
# from app.graph.utils import traced


# # Orchestrator LLM (use your working model here)
# _orchestrator_llm = ChatGoogleGenerativeAI(
#     model="gemini-3.1-flash-lite-preview",
#     google_api_key=settings.GEMINI_API_KEY,
# )


# # Build subgraphs once
# _flood_graph = build_flood_risk_graph()
# _response_graph = build_response_graph()


# @traced("orchestrator")
# def orchestrator_node(state: AgentState) -> Dict[str, Any]:
#     """
#     Parse the latest user message into:
#       - lat, lon, date
#       - intent: newquery | clarification | reportrequest | outofscope
#     """
#     messages = state.get("messages") or []
#     if not messages:
#         return {"intent": "outofscope"}

#     last_message = messages[-1]

#     prompt = (
#         "Extract the following from the user message and respond in JSON only, "
#         "with no extra commentary:\n"
#         "{\n"
#         '  \"lat\": float or null,\n'
#         '  \"lon\": float or null,\n'
#         '  \"date\": \"YYYY-MM-DD\" or null,\n'
#         '  \"intent\": \"newquery\" | \"clarification\" | \"reportrequest\" | \"outofscope\"\n'
#         "}\n\n"
#         f"User message: {last_message}"
#     )

#     response = _orchestrator_llm.invoke(prompt)  # [web:422][web:436]

#     # Normalize Gemini content: may be string or list of parts
#     content = response.content
#     if isinstance(content, list):
#         text_parts = []
#         for part in content:
#             if isinstance(part, dict) and "text" in part:
#                 text_parts.append(part["text"])
#             elif isinstance(part, str):
#                 text_parts.append(part)
#         content = "\n".join(text_parts)

#     txt = str(content).strip()

#     # Strip markdown code fences if present
#     if txt.startswith("```"):
#         txt = txt.strip("`")
#         if "\n" in txt:
#             first_line, rest = txt.split("\n", 1)
#             if first_line.strip().lower() in ("json", "js"):
#                 txt = rest

#     import json
#     parsed = json.loads(txt)

#     return {
#         "lat": parsed.get("lat"),
#         "lon": parsed.get("lon"),
#         "date": parsed.get("date"),
#         "intent": parsed.get("intent"),
#     }


# @traced("flood_risk_parent")
# def flood_risk_node(state: AgentState) -> Dict[str, Any]:
#     """
#     Call the Flood Risk subgraph.

#     Uses date to choose scenarios:
#       - year <= 2014 -> ['historical']
#       - year > 2014  -> ['ssp245', 'ssp585']
#     """
#     lat = state.get("lat")
#     lon = state.get("lon")
#     date_str = state.get("date")

#     if lat is None or lon is None or date_str is None:
#         raise ValueError("lat, lon, and date must be set before flood_risk_node.")

#     year = datetime.fromisoformat(date_str).year
#     if year <= 2014:
#         scenarios = ["historical"]
#     else:
#         scenarios = ["ssp245", "ssp585"]

#     # Invoke the flood-risk subgraph with its private state
#     result = _flood_graph.invoke(
#         {
#             "lat": lat,
#             "lon": lon,
#             "date": date_str,
#             "scenarios_to_run": scenarios,
#             "static_features": None,
#             "cmip6_hist": None,
#             "cmip6_ssp245": None,
#             "cmip6_ssp585": None,
#             "predictions": None,
#             "feature_importance": None,
#         }
#     )

#     return {
#         "predictions": result.get("predictions"),
#         "feature_importance": result.get("feature_importance"),
#     }


# @traced("response_parent")
# def response_node(state: AgentState) -> Dict[str, Any]:
#     """
#     Call the Response subgraph (LLM chat + stub PDF).

#     Reads:
#       - messages
#       - intent
#       - predictions
#       - feature_importance
#       - thread_id
#       - lat, lon, date

#     Writes:
#       - chat_response (normalized to a plain string)
#       - pdf_url
#     """
#     result = _response_graph.invoke(
#         {
#             "messages": state.get("messages") or [],
#             "intent": state.get("intent"),
#             "predictions": state.get("predictions"),
#             "feature_importance": state.get("feature_importance"),
#             "thread_id": state.get("thread_id", "default"),
#             "lat": state.get("lat"),
#             "lon": state.get("lon"),
#             "date": state.get("date"),
#             "chat_response": None,
#             "pdf_data": None,
#             "pdf_url": None,
#         }
#     )

#     raw_chat = result.get("chat_response")
#     chat_text = raw_chat

#     # Normalize Gemini-style content (list of text parts) into a single string
#     if isinstance(raw_chat, list):
#         parts = []
#         for part in raw_chat:
#             if isinstance(part, dict) and "text" in part:
#                 parts.append(part["text"])
#             elif isinstance(part, str):
#                 parts.append(part)
#         chat_text = "\n".join(parts)

#     return {
#         "chat_response": chat_text,
#         "pdf_url": result.get("pdf_url"),
#     }


# def route_intent(state: AgentState) -> str:
#     """
#     Decide where to go after orchestrator:
#       - newquery       -> flood_risk
#       - clarification  -> response (follow-up chat)
#       - reportrequest  -> response (PDF usage)
#       - outofscope     -> end
#     """
#     intent = state.get("intent")
#     if intent == "newquery":
#         return "flood_risk"
#     if intent in ("clarification", "reportrequest"):
#         return "response"
#     return "end"


# def build_parent_graph():
#     """
#     Parent graph:

#       START -> orchestrator
#               |
#               | (newquery)       -> flood_risk -> response -> END
#               | (clarification/
#               |  reportrequest)  -> response   -> END
#               | (outofscope)     -> END
#     """
#     builder = StateGraph(AgentState)  #[2][1]

#     builder.add_node("orchestrator", orchestrator_node)
#     builder.add_node("flood_risk", flood_risk_node)
#     builder.add_node("response", response_node)

#     builder.add_edge(START, "orchestrator")
#     builder.add_conditional_edges(
#         "orchestrator",
#         route_intent,
#         {
#             "flood_risk": "flood_risk",
#             "response": "response",
#             "end": END,
#         },
#     )

#     builder.add_edge("flood_risk", "response")
#     builder.add_edge("response", END)

#     graph = builder.compile(checkpointer=MemorySaver())  #[7][8]
#     return graph

# app_graph = build_parent_graph()