from __future__ import annotations

from typing import Any, Dict, List

from langchain_google_genai import ChatGoogleGenerativeAI
from app.core.config import settings
from app.graph.response.state import ResponseState


llm = ChatGoogleGenerativeAI(
    model="gemini-2.0-flash",
    google_api_key=settings.GEMINI_API_KEY,
)


def _normalize_predictions(predictions: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows = []
    if not isinstance(predictions, dict):
        return rows

    for scenario, payload in predictions.items():
        if not isinstance(payload, dict):
            continue

        prob = payload.get("probability", payload.get("score", 0.0))
        label = payload.get("label", "Unknown")

        try:
            prob = float(prob)
        except Exception:
            prob = 0.0

        rows.append(
            {
                "scenario": str(scenario),
                "label": str(label),
                "probability": prob,
            }
        )

    rows.sort(key=lambda x: x["probability"], reverse=True)
    return rows


def _normalize_content(content: Any) -> str:
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict) and "text" in part:
                parts.append(part["text"])
            elif isinstance(part, str):
                parts.append(part)
        return "\n".join(parts).strip()
    return str(content).strip()


def chat_agent_node(state: ResponseState):
    messages = state.get("messages") or []
    user_message = messages[-1] if messages else ""
    intent = state.get("intent") or "generalchat"
    predictions = state.get("predictions") or {}
    importance = state.get("feature_importance") or []
    pdf_url = state.get("pdf_url")

    scenario_rows = _normalize_predictions(predictions)
    has_results = len(scenario_rows) > 0

    scenario_text = "\n".join(
        f"- {r['scenario']}: label={r['label']}, probability={r['probability']:.2%}"
        for r in scenario_rows
    ) or "- No scenario results available"

    top_drivers = ", ".join(
        str(item.get("feature") or item.get("name"))
        for item in importance[:5]
        if isinstance(item, dict)
    ) or "None"

    prompt = f"""
You are a friendly flood-risk assistant.

Your tone should feel natural, warm, and helpful.
Do NOT sound like a system log, dashboard dump, or template.
Do NOT list missing internal fields like "I don't have latitude/longitude" unless the user is actually asking for a flood-risk estimate and those details are required.
For greetings like "hi" or "hello", respond casually and invite the user to ask about flood risk for a location and date.
If no prediction context exists yet, do not mention missing scenario results, feature drivers, or report URLs unless the user specifically asks.
If prediction context exists, explain it in a conversational way.

User message:
{user_message}

Intent:
{intent}

Assessment context:
- Latitude: {state.get("lat")}
- Longitude: {state.get("lon")}
- Date: {state.get("date")}

Has prediction results:
{has_results}

Scenario results:
{scenario_text}

Top feature drivers:
{top_drivers}

PDF URL:
{pdf_url if pdf_url else "None"}

Response rules:
1. If the user is greeting or making small talk, give a short, friendly greeting and one example of how they can ask a flood-risk question.
2. If the user is asking for a flood-risk analysis but key info is missing, politely ask only for the missing location and/or date.
3. If results exist, summarize the flood risk clearly in plain English.
4. If multiple scenarios exist, briefly compare them without sounding too technical.
5. Mention top drivers only when results exist and it helps the explanation.
6. If a PDF was generated, tell the user they can download it from the Reports menu in the chat panel. Do NOT include API paths, URLs, or file paths in your reply.
7. Keep the reply concise, natural, and conversational.
""".strip()

    response = llm.invoke(prompt)
    return {"chat_response": _normalize_content(response.content)}

#working on 19th may 1pm
# # app/graph/response/nodes/chat_agent.py
# from typing import Dict, Any, List

# from langchain_google_genai import ChatGoogleGenerativeAI
# from app.core.config import settings
# from app.graph.response.state import ResponseState

# llm = ChatGoogleGenerativeAI(
#     model="gemini-3.1-flash-lite-preview",
#     google_api_key=settings.GEMINI_API_KEY,
# )


# def _normalize_message(msg: Any) -> str:
#     if isinstance(msg, dict):
#         return str(msg.get("content", "")).strip()
#     return str(msg).strip()


# def _format_predictions(predictions: Dict[str, Any]) -> str:
#     if not isinstance(predictions, dict) or not predictions:
#         return "No prediction results are currently available."

#     lines = []
#     for scenario, pred in predictions.items():
#         probability = pred.get("probability")
#         label = pred.get("label", "Unknown")

#         if isinstance(probability, (int, float)):
#             prob_text = f"{probability:.3%}"
#         else:
#             prob_text = "Unknown"

#         lines.append(
#             f"- Scenario: {scenario}, Risk label: {label}, Probability: {prob_text}"
#         )
#     return "\n".join(lines)


# def _format_top_features(feature_importance: List[Dict[str, Any]]) -> str:
#     if not feature_importance:
#         return "No feature importance is available."

#     rows = []
#     for f in feature_importance[:5]:
#         name = f.get("name") or f.get("feature") or "unknown_feature"
#         value = f.get("value", "unknown")
#         importance = f.get("importance", 0)

#         if isinstance(importance, (int, float)):
#             importance_text = f"{importance:.3f}"
#         else:
#             importance_text = "unknown"

#         rows.append(
#             f"- {name}: value={value}, importance={importance_text}"
#         )
#     return "\n".join(rows)


# def chat_agent_node(state: ResponseState) -> Dict[str, Any]:
#     """
#     Conversational response node for:
#     - fresh prediction explanations
#     - follow-up questions about prior predictions
#     - greetings / general chat
#     - incomplete flood-risk requests
#     - out-of-scope messages
#     """
#     messages = state.get("messages") or []
#     user_msg = _normalize_message(messages[-1]) if messages else "Hello"

#     intent = state.get("intent") or "generalchat"
#     predictions = state.get("predictions") or {}
#     feature_importance = state.get("feature_importance") or []
#     lat = state.get("lat")
#     lon = state.get("lon")
#     date = state.get("date")

#     has_predictions = isinstance(predictions, dict) and bool(predictions)
#     has_location = lat is not None and lon is not None
#     has_date = date is not None

#     prediction_block = _format_predictions(predictions)
#     features_block = _format_top_features(feature_importance)

#     system_prompt = """
# You are a helpful flood-risk assistant.

# Your job is to respond naturally and robustly in a chat interface.

# Behavior rules:
# - If prediction results are available, explain them clearly in plain language.
# - If the user asks a follow-up question about earlier flood-risk results, answer using the available predictions and top features.
# - If the user greets you or sends casual chat, respond briefly and warmly, then mention what you can help with.
# - If the user seems to want a flood-risk calculation but location or date is missing, ask specifically for the missing fields.
# - If the message is unrelated to flood risk, reply briefly that you specialize in flood-risk assessment and can help with location/date-based risk questions.
# - Do not invent prediction values.
# - Do not say risk is 0% or Unknown unless explicitly explaining that no prediction has been run yet.
# - Keep responses concise: usually 2 to 5 sentences.
# - If available, mention the location/date context naturally.
# """.strip()

#     prompt = f"""
# Current turn context
# - User message: {user_msg}
# - Intent: {intent}
# - Has predictions: {has_predictions}
# - Has location: {has_location}
# - Has date: {has_date}
# - Latitude: {lat}
# - Longitude: {lon}
# - Date: {date}

# Prediction results
# {prediction_block}

# Top risk drivers
# {features_block}

# Write the best assistant reply for this turn.
# """.strip()

#     response = llm.invoke(
#         [
#             ("system", system_prompt),
#             ("human", prompt),
#         ]
#     )

#     return {"chat_response": response.content}




#working on 18th May 1 pm
# # app/graph/response/nodes/chat_agent.py
# from typing import Dict, Any, List

# from langchain_google_genai import ChatGoogleGenerativeAI  # [web:422][web:436]
# from app.core.config import settings
# from app.graph.response.state import ResponseState


# llm = ChatGoogleGenerativeAI(
#     model="gemini-3.1-flash-lite-preview",
#     google_api_key=settings.GEMINI_API_KEY,
# )


# def chat_agent_node(state: ResponseState) -> Dict[str, Any]:
#     """
#     Turn predictions + feature importance into a natural-language explanation.
#     """
#     messages: List[str] = state.get("messages") or []
#     user_msg = messages[-1] if messages else "User asked about flood risk."

#     predictions = state.get("predictions") or {}
#     feature_importance = state.get("feature_importance") or []

#     if isinstance(predictions, dict) and predictions:
#         scenario = next(iter(predictions.keys()))
#         pred = predictions[scenario]
#         prob = pred.get("probability", 0.0)
#         label = pred.get("label", "Unknown")
#     else:
#         scenario = "Unknown"
#         prob = 0.0
#         label = "Unknown"

#     top_features_text = ", ".join(
#         f"{f.get('name')} (value={f.get('value')}, importance={f.get('importance'):.3f})"
#         for f in feature_importance[:3]
#     ) if feature_importance else "No feature importance available"

#     prompt = (
#         "You are a flood risk analyst.\n"
#         f"The user asked: {user_msg}\n\n"
#         "Model results:\n"
#         f"- Scenario: {scenario}\n"
#         f"- Probability: {prob:.3%}\n"
#         f"- Label: {label}\n"
#         f"- Top drivers: {top_features_text}\n\n"
#         "Explain the flood risk clearly in 3–6 sentences, in plain language.\n"
#         "Mention the risk level, what drives it, and any practical implications.\n"
#     )

#     response = llm.invoke(prompt)
#     return {"chat_response": response.content}