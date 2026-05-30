from __future__ import annotations

import re
import uuid
from datetime import datetime
from typing import Dict, Any, List

from app.graph.response.state import ResponseState
from app.core.run_log import get_events


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)
    except Exception:
        return default


def _slugify(value: str) -> str:
    value = (value or "").strip().lower()
    value = value.replace(" ", "-")
    value = value.replace("/", "-")
    value = value.replace(",", "")
    value = value.replace("(", "")
    value = value.replace(")", "")
    value = value.replace(".", "p")
    value = re.sub(r"[^a-z0-9_-]+", "-", value)
    value = re.sub(r"-{2,}", "-", value).strip("-_")
    return value or "unknown"


def _titleize_feature(name: str) -> str:
    return str(name).replace("_", " ").strip().title()


def _location_label(state: ResponseState) -> str:
    lat = state.get("lat")
    lon = state.get("lon")
    if lat is None or lon is None:
        return "Unknown location"
    return f"Lat {lat}, Lon {lon}"


def _location_slug(state: ResponseState) -> str:
    lat = state.get("lat")
    lon = state.get("lon")
    if lat is not None and lon is not None:
        return f"lat-{str(lat).replace('.', 'p')}_lon-{str(lon).replace('.', 'p')}"
    return "unknown-location"


def _filename_part(value: Any) -> str:
    value = str(value or "unknown").strip()
    value = re.sub(r"[^a-zA-Z0-9._-]+", "-", value)
    return value.strip("-_") or "unknown"


def _scenario_tag(predictions: Any) -> str:
    if not isinstance(predictions, dict) or not predictions:
        return "unknown-scenario"

    keys = set(str(k).lower() for k in predictions.keys())

    if keys == {"historical"}:
        return "hist"
    if keys == {"ssp245", "ssp585"}:
        return "ssp245-ssp585"
    return "-".join(sorted(_slugify(k) for k in keys))


def _build_download_name(state: ResponseState, predictions: Any) -> str:
    lat_part = _filename_part(state.get("lat"))
    lon_part = _filename_part(state.get("lon"))
    date_part = _filename_part(state.get("date"))
    return f"flood_risk_{lat_part}__{lon_part}__{date_part}.pdf"


def _normalize_predictions(predictions: Any) -> List[Dict[str, Any]]:
    if not isinstance(predictions, dict):
        return []

    scenario_results: List[Dict[str, Any]] = []
    for scenario, payload in predictions.items():
        if not isinstance(payload, dict):
            continue

        probability = payload.get("probability", payload.get("score", 0.0))
        label = payload.get("label", "Unknown")

        scenario_results.append(
            {
                "scenario": str(scenario),
                "label": str(label),
                "probability": _safe_float(probability, 0.0),
            }
        )

    scenario_results.sort(key=lambda x: x["probability"], reverse=True)
    return scenario_results


def _headline_from_results(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not results:
        return {
            "headline_label": "Unknown",
            "headline_probability": 0.0,
            "headline_scenario": "unknown",
            "plain_english": "No prediction results were available for this report.",
        }

    top = results[0]
    label = top["label"]
    probability = top["probability"]
    scenario = top["scenario"]

    plain = (
        f"The highest reported modeled flood risk in this run is {label.lower()} under the "
        f"{scenario.upper()} scenario, with probability {probability:.2%}."
    )

    if len(results) > 1:
        lowest = results[-1]
        plain += (
            f" Across scenarios, reported probabilities range from {lowest['probability']:.2%} "
            f"to {probability:.2%}, indicating scenario-dependent variation in projected risk."
        )

    return {
        "headline_label": label,
        "headline_probability": probability,
        "headline_scenario": scenario,
        "plain_english": plain,
    }


def _scenario_analysis(results: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    analyses: List[Dict[str, str]] = []
    if not results:
        return analyses

    max_prob = max(r["probability"] for r in results)
    min_prob = min(r["probability"] for r in results)
    spread = max_prob - min_prob

    for item in results:
        scenario = item["scenario"].upper()
        prob = item["probability"]
        label = item["label"]

        if spread < 0.05:
            comparison = "Scenario results are tightly clustered, suggesting relatively stable modeled risk across the available pathways."
        elif prob == max_prob:
            comparison = "This is the highest-risk scenario in the current run and should be treated as the upper-end modeled case among the computed scenarios."
        elif prob == min_prob:
            comparison = "This is the lowest-risk scenario in the current run and represents the lower-end modeled case among the computed scenarios."
        else:
            comparison = "This scenario sits between the highest and lowest modeled results, indicating moderate scenario sensitivity."

        analyses.append(
            {
                "scenario": scenario,
                "title": f"{scenario} scenario",
                "body": (
                    f"The model assigned a {label.lower()} flood-risk label with probability {prob:.2%}. "
                    f"{comparison}"
                ),
            }
        )

    return analyses


def _normalize_top_drivers(feature_importance: Any) -> List[Dict[str, Any]]:
    if not isinstance(feature_importance, list):
        return []

    cleaned: List[Dict[str, Any]] = []

    for idx, item in enumerate(feature_importance, start=1):
        if not isinstance(item, dict):
            continue

        raw_name = item.get("feature") or item.get("name") or "Unknown"
        raw_value = item.get("value")
        raw_importance = item.get("importance", 0.0)

        cleaned.append(
            {
                "rank": idx,
                "name": str(raw_name),
                "display_name": _titleize_feature(str(raw_name)),
                "value": raw_value,
                "importance": _safe_float(raw_importance, 0.0),
            }
        )

    cleaned.sort(key=lambda x: x["importance"], reverse=True)

    for idx, item in enumerate(cleaned, start=1):
        item["rank"] = idx

    return cleaned[:10]


def _build_interpretation(
    summary: Dict[str, Any],
    top_drivers: List[Dict[str, Any]],
    scenario_results: List[Dict[str, Any]],
) -> List[str]:
    bullets: List[str] = []

    label = str(summary.get("headline_label", "Unknown")).lower()
    scenario = str(summary.get("headline_scenario", "unknown")).upper()

    bullets.append(f"The highest modeled flood-risk outcome in this run is {label} under {scenario}.")

    if top_drivers:
        bullets.append(
            "The strongest reported drivers in this assessment are "
            + ", ".join(driver["display_name"] for driver in top_drivers[:3])
            + "."
        )

    if len(scenario_results) > 1:
        spread = max(x["probability"] for x in scenario_results) - min(x["probability"] for x in scenario_results)
        bullets.append(
            f"The probability spread across scenarios is {spread:.2%}, which helps indicate how sensitive the result is to scenario choice."
        )

    bullets.append(
        "This report should be interpreted as a model-based planning and screening output, not as a real-time operational flood warning."
    )

    return bullets


def _build_caveats() -> List[str]:
    return [
        "This is a model-based flood-risk estimate and not a real-time flood alert or forecasting bulletin.",
        "Results depend on the quality and completeness of extracted static and climate input features.",
        "Differences between scenario outputs should be interpreted as modeled pathway variation, not certainty about future events.",
        "The report supports planning, screening, and communication tasks, but it does not replace local expertise, field validation, or official warnings.",
    ]


def _format_timestamp(ts: Any) -> str:
    if ts is None:
        return "-"
    return str(ts)


def _friendly_agent_name(node_name: str) -> str:
    node_lower = str(node_name).lower()

    if "orchestrator" in node_lower:
        return "Request Orchestrator"
    if "static" in node_lower and "extractor" in node_lower:
        return "Static Feature Extractor"
    if "cmip6_hist" in node_lower:
        return "Historical Climate Extractor"
    if "cmip6_ssp245" in node_lower:
        return "Climate Extractor (SSP245)"
    if "cmip6_ssp585" in node_lower:
        return "Climate Extractor (SSP585)"
    if "ml_model" in node_lower:
        return "Flood Risk Model"
    if "response_supervisor" in node_lower:
        return "Response Supervisor"
    if "chat_agent" in node_lower:
        return "Chat Agent"
    if "pdf_agent" in node_lower:
        return "PDF Agent"
    if "flood_risk_parent" in node_lower:
        return "Flood Risk Pipeline"
    if "response_parent" in node_lower:
        return "Response Pipeline"

    return str(node_name).replace("_", " ").title()


def _timeline_description(node_name: str, stage: str, output_data: Any) -> str:
    node_lower = str(node_name).lower()

    if "orchestrator" in node_lower:
        return "Parsed the user request, extracted the target location and date, and initialized the flood-risk workflow."

    if "static" in node_lower and "extractor" in node_lower:
        return "Retrieved static geographic attributes such as elevation, slope, land cover, flood zone, and distance to water."

    if "cmip6_hist" in node_lower:
        return "Fetched historical climate variables including precipitation, temperature, humidity, runoff, and soil moisture."

    if "cmip6_ssp245" in node_lower:
        return "Fetched projected climate variables for the SSP245 pathway to support medium-emissions scenario assessment."

    if "cmip6_ssp585" in node_lower:
        return "Fetched projected climate variables for the SSP585 pathway to support high-emissions scenario assessment."

    if "ml_model" in node_lower:
        return "Combined the extracted geographic and climate features and generated modeled flood-risk probabilities and labels."

    if "response_supervisor" in node_lower:
        return "Prepared structured report content, including summary, scenario comparison, key drivers, interpretation, caveats, and report metadata."

    if "chat_agent" in node_lower:
        return "Converted the model output into a natural-language explanation for the chat response."

    if "pdf_agent" in node_lower:
        return "Rendered the structured flood-risk assessment into a downloadable PDF report."

    if "response" in stage.lower():
        return "Processed response-stage content and advanced the workflow toward the final user-facing output."

    if "risk" in stage.lower():
        return "Processed model-related computation for the current request."

    return "Executed an internal workflow step used in the final assessment."


def _build_trace_timeline(run_id: str | None) -> List[Dict[str, Any]]:
    if not run_id:
        return []

    events = get_events(run_id) or []
    timeline: List[Dict[str, Any]] = []
    seen = set()

    for event in events:
        node = getattr(event, "node", "unknown")
        timestamp = _format_timestamp(getattr(event, "timestamp", None))
        output_data = getattr(event, "output", None)

        stage = "Response"
        node_lower = str(node).lower()
        if "orchestrator" in node_lower:
            stage = "Orchestration"
        elif "flood" in node_lower or "cmip6" in node_lower or "extractor" in node_lower or "ml_model" in node_lower:
            stage = "Risk Computation"

        key = (stage, str(node))
        if key in seen:
            continue
        seen.add(key)

        timeline.append(
            {
                "step": len(timeline) + 1,
                "timestamp": timestamp,
                "phase": stage,
                "agent": _friendly_agent_name(str(node)),
                "description": _timeline_description(str(node), stage, output_data),
            }
        )

    return timeline


def response_supervisor_node(state: ResponseState) -> Dict[str, Any]:
    intent = state.get("intent") or "generalchat"
    predictions = state.get("predictions") or {}
    feature_importance = state.get("feature_importance") or []
    need_pdf = intent in ("newquery", "reportrequest")

    pdf_data = None
    pdf_url = None
    pdf_download_name = None
    report_id = None

    if need_pdf:
        scenario_results = _normalize_predictions(predictions)
        summary = _headline_from_results(scenario_results)
        top_drivers = _normalize_top_drivers(feature_importance)
        scenario_analysis = _scenario_analysis(scenario_results)
        run_id = state.get("run_id") or state.get("thread_id")
        timeline = _build_trace_timeline(run_id)
        pdf_download_name = _build_download_name(state, predictions)
        report_id = str(uuid.uuid4())
        pdf_url = f"/api/v1/report/{report_id}"

        pdf_data = {
            "report_title": "Flood Risk Assessment Report",
            "generated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
            "thread_id": state.get("thread_id"),
            "run_id": run_id,
            "report_id": report_id,
            "report_download_name": pdf_download_name,
            "location": {
                "name": _location_label(state),
                "lat": state.get("lat"),
                "lon": state.get("lon"),
            },
            "request": {
                "resolved_date": state.get("date"),
                "date_note": "Assessment date resolved from the current request.",
            },
            "summary": summary,
            "scenario_results": scenario_results,
            "scenario_analysis": scenario_analysis,
            "top_drivers": top_drivers,
            "interpretation": _build_interpretation(summary, top_drivers, scenario_results),
            "caveats": _build_caveats(),
            "trace_timeline": timeline,
            "pdf_url": pdf_url,
        }

    return {
        "pdf_data": pdf_data,
        "pdf_url": pdf_url,
        "pdf_download_name": pdf_download_name,
        "report_id": report_id,
    }


# from __future__ import annotations

# import re
# from datetime import datetime
# from typing import Dict, Any, List

# from app.graph.response.state import ResponseState
# from app.core.run_log import get_events


# def _safe_float(value: Any, default: float = 0.0) -> float:
#     try:
#         if value is None:
#             return default
#         return float(value)
#     except Exception:
#         return default


# def _slugify(value: str) -> str:
#     value = (value or "").strip().lower()
#     value = value.replace(" ", "-")
#     value = value.replace("/", "-")
#     value = value.replace(",", "")
#     value = value.replace("(", "")
#     value = value.replace(")", "")
#     value = value.replace(".", "p")
#     value = re.sub(r"[^a-z0-9_-]+", "-", value)
#     value = re.sub(r"-{2,}", "-", value).strip("-_")
#     return value or "unknown"


# def _titleize_feature(name: str) -> str:
#     return str(name).replace("_", " ").strip().title()


# def _location_label(state: ResponseState) -> str:
#     lat = state.get("lat")
#     lon = state.get("lon")
#     if lat is None or lon is None:
#         return "Unknown location"
#     return f"Lat {lat}, Lon {lon}"


# def _location_slug(state: ResponseState) -> str:
#     lat = state.get("lat")
#     lon = state.get("lon")
#     if lat is not None and lon is not None:
#         return f"lat-{str(lat).replace('.', 'p')}_lon-{str(lon).replace('.', 'p')}"
#     return "unknown-location"


# def _scenario_tag(predictions: Any) -> str:
#     if not isinstance(predictions, dict) or not predictions:
#         return "unknown-scenario"

#     keys = set(str(k).lower() for k in predictions.keys())

#     if keys == {"historical"}:
#         return "hist"
#     if keys == {"ssp245", "ssp585"}:
#         return "ssp245-ssp585"
#     return "-".join(sorted(_slugify(k) for k in keys))


# def _build_download_name(state: ResponseState, predictions: Any) -> str:
#     location_part = _location_slug(state)
#     date_part = state.get("date") or "unknown-date"
#     scenario_part = _scenario_tag(predictions)
#     return f"flood-risk_{location_part}_{date_part}_{scenario_part}.pdf"


# def _normalize_predictions(predictions: Any) -> List[Dict[str, Any]]:
#     if not isinstance(predictions, dict):
#         return []

#     scenario_results: List[Dict[str, Any]] = []
#     for scenario, payload in predictions.items():
#         if not isinstance(payload, dict):
#             continue

#         probability = payload.get("probability", payload.get("score", 0.0))
#         label = payload.get("label", "Unknown")

#         scenario_results.append(
#             {
#                 "scenario": str(scenario),
#                 "label": str(label),
#                 "probability": _safe_float(probability, 0.0),
#             }
#         )

#     scenario_results.sort(key=lambda x: x["probability"], reverse=True)
#     return scenario_results


# def _headline_from_results(results: List[Dict[str, Any]]) -> Dict[str, Any]:
#     if not results:
#         return {
#             "headline_label": "Unknown",
#             "headline_probability": 0.0,
#             "headline_scenario": "unknown",
#             "plain_english": "No prediction results were available for this report.",
#         }

#     top = results[0]
#     label = top["label"]
#     probability = top["probability"]
#     scenario = top["scenario"]

#     plain = (
#         f"The highest reported modeled flood risk in this run is {label.lower()} under the "
#         f"{scenario.upper()} scenario, with probability {probability:.2%}."
#     )

#     if len(results) > 1:
#         lowest = results[-1]
#         plain += (
#             f" Across scenarios, reported probabilities range from {lowest['probability']:.2%} "
#             f"to {probability:.2%}, indicating scenario-dependent variation in projected risk."
#         )

#     return {
#         "headline_label": label,
#         "headline_probability": probability,
#         "headline_scenario": scenario,
#         "plain_english": plain,
#     }


# def _scenario_analysis(results: List[Dict[str, Any]]) -> List[Dict[str, str]]:
#     analyses: List[Dict[str, str]] = []
#     if not results:
#         return analyses

#     max_prob = max(r["probability"] for r in results)
#     min_prob = min(r["probability"] for r in results)
#     spread = max_prob - min_prob

#     for item in results:
#         scenario = item["scenario"].upper()
#         prob = item["probability"]
#         label = item["label"]

#         if spread < 0.05:
#             comparison = "Scenario results are tightly clustered, suggesting relatively stable modeled risk across the available pathways."
#         elif prob == max_prob:
#             comparison = "This is the highest-risk scenario in the current run and should be treated as the upper-end modeled case among the computed scenarios."
#         elif prob == min_prob:
#             comparison = "This is the lowest-risk scenario in the current run and represents the lower-end modeled case among the computed scenarios."
#         else:
#             comparison = "This scenario sits between the highest and lowest modeled results, indicating moderate scenario sensitivity."

#         analyses.append(
#             {
#                 "scenario": scenario,
#                 "title": f"{scenario} scenario",
#                 "body": (
#                     f"The model assigned a {label.lower()} flood-risk label with probability {prob:.2%}. "
#                     f"{comparison}"
#                 ),
#             }
#         )

#     return analyses


# def _normalize_top_drivers(feature_importance: Any) -> List[Dict[str, Any]]:
#     if not isinstance(feature_importance, list):
#         return []

#     cleaned: List[Dict[str, Any]] = []

#     for idx, item in enumerate(feature_importance, start=1):
#         if not isinstance(item, dict):
#             continue

#         raw_name = item.get("feature") or item.get("name") or "Unknown"
#         raw_value = item.get("value")
#         raw_importance = item.get("importance", 0.0)

#         cleaned.append(
#             {
#                 "rank": idx,
#                 "name": str(raw_name),
#                 "display_name": _titleize_feature(str(raw_name)),
#                 "value": raw_value,
#                 "importance": _safe_float(raw_importance, 0.0),
#             }
#         )

#     cleaned.sort(key=lambda x: x["importance"], reverse=True)

#     for idx, item in enumerate(cleaned, start=1):
#         item["rank"] = idx

#     return cleaned[:10]


# def _build_interpretation(
#     summary: Dict[str, Any],
#     top_drivers: List[Dict[str, Any]],
#     scenario_results: List[Dict[str, Any]],
# ) -> List[str]:
#     bullets: List[str] = []

#     label = str(summary.get("headline_label", "Unknown")).lower()
#     scenario = str(summary.get("headline_scenario", "unknown")).upper()

#     bullets.append(f"The highest modeled flood-risk outcome in this run is {label} under {scenario}.")

#     if top_drivers:
#         bullets.append(
#             "The strongest reported drivers in this assessment are "
#             + ", ".join(driver["display_name"] for driver in top_drivers[:3])
#             + "."
#         )

#     if len(scenario_results) > 1:
#         spread = max(x["probability"] for x in scenario_results) - min(x["probability"] for x in scenario_results)
#         bullets.append(
#             f"The probability spread across scenarios is {spread:.2%}, which helps indicate how sensitive the result is to scenario choice."
#         )

#     bullets.append(
#         "This report should be interpreted as a model-based planning and screening output, not as a real-time operational flood warning."
#     )

#     return bullets


# def _build_caveats() -> List[str]:
#     return [
#         "This is a model-based flood-risk estimate and not a real-time flood alert or forecasting bulletin.",
#         "Results depend on the quality and completeness of extracted static and climate input features.",
#         "Differences between scenario outputs should be interpreted as modeled pathway variation, not certainty about future events.",
#         "The report supports planning, screening, and communication tasks, but it does not replace local expertise, field validation, or official warnings.",
#     ]


# def _format_timestamp(ts: Any) -> str:
#     if ts is None:
#         return "-"
#     return str(ts)


# def _timeline_action_result(node_name: str, stage: str, output_data: Any) -> Dict[str, str]:
#     node_lower = str(node_name).lower()

#     if "orchestrator" in node_lower:
#         return {
#             "action": "Parsed the user request and extracted the target location, date, and routing intent.",
#             "result": "Initialized the workflow for a point-specific flood-risk assessment.",
#         }

#     if "static" in node_lower and "extractor" in node_lower:
#         return {
#             "action": "Retrieved static geographic attributes for the selected coordinates.",
#             "result": "Collected terrain and exposure factors such as elevation, slope, land cover, flood zone, and distance to water.",
#         }

#     if "cmip6_hist" in node_lower:
#         return {
#             "action": "Fetched historical climate variables for the selected point and date.",
#             "result": "Prepared historical precipitation, temperature, humidity, runoff, and soil moisture inputs for modeling.",
#         }

#     if "cmip6_ssp245" in node_lower:
#         return {
#             "action": "Fetched projected climate variables under the SSP245 pathway.",
#             "result": "Prepared a medium-emissions future climate input set for flood-risk evaluation.",
#         }

#     if "cmip6_ssp585" in node_lower:
#         return {
#             "action": "Fetched projected climate variables under the SSP585 pathway.",
#             "result": "Prepared a high-emissions future climate input set for flood-risk evaluation.",
#         }

#     if "ml_model" in node_lower:
#         result_text = "Generated the flood-risk probability score and categorical label."
#         if isinstance(output_data, dict):
#             preds = output_data.get("predictions")
#             if isinstance(preds, dict) and preds:
#                 result_text = "Generated modeled flood-risk probabilities and labels across the computed scenario set."
#         return {
#             "action": "Combined geographic and climate features and ran the trained flood-risk model.",
#             "result": result_text,
#         }

#     if "response_supervisor" in node_lower:
#         return {
#             "action": "Prepared structured report content and response metadata.",
#             "result": "Assembled the inputs required for final chat and PDF generation.",
#         }

#     if "chat_agent" in node_lower:
#         return {
#             "action": "Converted model outputs into a human-readable explanation.",
#             "result": "Produced the conversational summary shown in the chat interface.",
#         }

#     if "pdf_agent" in node_lower:
#         return {
#             "action": "Rendered the structured report into PDF format.",
#             "result": "Created the downloadable flood-risk report artifact.",
#         }

#     if "response" in stage.lower():
#         return {
#             "action": "Processed response-stage content for delivery.",
#             "result": "Advanced the workflow toward the final user-facing output.",
#         }

#     if "risk" in stage.lower():
#         return {
#             "action": "Processed model-related computation for the current request.",
#             "result": "Advanced the flood-risk evaluation using the available inputs.",
#         }

#     return {
#         "action": "Executed a workflow step in the assessment pipeline.",
#         "result": "Produced intermediate output used by downstream steps.",
#     }


# def _build_trace_timeline(run_id: str | None) -> List[Dict[str, Any]]:
#     if not run_id:
#         return []

#     events = get_events(run_id) or []
#     timeline: List[Dict[str, Any]] = []

#     for idx, event in enumerate(events, start=1):
#         node = getattr(event, "node", "unknown")
#         status = getattr(event, "status", "unknown")
#         timestamp = _format_timestamp(getattr(event, "timestamp", None))
#         output_data = getattr(event, "output", None)

#         stage = "Response"
#         node_lower = str(node).lower()
#         if "orchestrator" in node_lower:
#             stage = "Orchestration"
#         elif "flood" in node_lower or "cmip6" in node_lower or "extractor" in node_lower or "ml_model" in node_lower:
#             stage = "Risk Computation"

#         action_result = _timeline_action_result(str(node), stage, output_data)

#         timeline.append(
#             {
#                 "step": idx,
#                 "timestamp": timestamp,
#                 "stage": stage,
#                 "node": str(node),
#                 "status": str(status),
#                 "action": action_result["action"],
#                 "result": action_result["result"],
#             }
#         )

#     return timeline


# def response_supervisor_node(state: ResponseState) -> Dict[str, Any]:
#     intent = state.get("intent") or "generalchat"
#     predictions = state.get("predictions") or {}
#     feature_importance = state.get("feature_importance") or []
#     need_pdf = intent in ("newquery", "reportrequest")

#     pdf_data = None
#     pdf_url = None
#     pdf_download_name = None

#     if need_pdf:
#         scenario_results = _normalize_predictions(predictions)
#         summary = _headline_from_results(scenario_results)
#         top_drivers = _normalize_top_drivers(feature_importance)
#         scenario_analysis = _scenario_analysis(scenario_results)
#         run_id = state.get("run_id") or state.get("thread_id")
#         timeline = _build_trace_timeline(run_id)
#         pdf_download_name = _build_download_name(state, predictions)
#         pdf_url = f"/api/v1/report/{state.get('thread_id', 'default')}"

#         pdf_data = {
#             "report_title": "Flood Risk Assessment Report",
#             "generated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
#             "thread_id": state.get("thread_id"),
#             "run_id": run_id,
#             "report_download_name": pdf_download_name,
#             "location": {
#                 "name": _location_label(state),
#                 "lat": state.get("lat"),
#                 "lon": state.get("lon"),
#             },
#             "request": {
#                 "resolved_date": state.get("date"),
#                 "date_note": "Assessment date resolved from the current request.",
#             },
#             "summary": summary,
#             "scenario_results": scenario_results,
#             "scenario_analysis": scenario_analysis,
#             "top_drivers": top_drivers,
#             "interpretation": _build_interpretation(summary, top_drivers, scenario_results),
#             "caveats": _build_caveats(),
#             "trace_timeline": timeline,
#             "pdf_url": pdf_url,
#         }

#     return {
#         "pdf_data": pdf_data,
#         "pdf_url": pdf_url,
#         "pdf_download_name": pdf_download_name,
#     }







#working on 19th may 1 pm
# # app/graph/response/nodes/response_supervisor.py
# from typing import Dict, Any

# from langchain_google_genai import ChatGoogleGenerativeAI  # [web:422][web:436]
# from app.core.config import settings
# from app.graph.response.state import ResponseState


# llm = ChatGoogleGenerativeAI(
#     model="gemini-2.0-flash",
#     google_api_key=settings.GEMINI_API_KEY,
# )


# def response_supervisor_node(state: ResponseState) -> Dict[str, Any]:
#     """
#     Prepare pdf_data and decide whether a PDF is needed.

#     - needspdf is true if intent is 'reportrequest' or 'newquery'
#     - pdf_data is None if we don't plan to generate a PDF
#     """
#     intent = state.get("intent") or "newquery"
#     predictions = state.get("predictions") or {}
#     feature_importance = state.get("feature_importance") or []

#     needspdf = intent in ("reportrequest", "newquery")

#     if isinstance(predictions, dict) and predictions:
#         main_scenario = next(iter(predictions.keys()))
#         main_pred = predictions[main_scenario]
#     else:
#         main_scenario = "Unknown"
#         main_pred = {"probability": 0.0, "label": "Unknown"}

#     pdfdata = None
#     if needspdf:
#         pdfdata = {
#             "location": {
#                 "lat": state.get("lat"),
#                 "lon": state.get("lon"),
#             },
#             "date": state.get("date"),
#             "scenario": main_scenario,
#             "risk_score": main_pred.get("probability"),
#             "risk_label": main_pred.get("label"),
#             "feature_importance": feature_importance,
#         }

#     return {
#         "pdf_data": pdfdata,
#     }
