from typing import List

from fastapi import APIRouter

from app.api.schemas import (
    ChatRequest,
    ChatResponse,
    PredictionResult,
    PredictionSummary,
    Scenario,
    MultiScenarioPredictionSummary,
)
from app.services.ml.pipeline import run_point_prediction
from app.services.gee.cmip6 import choose_scenario_for_date

from app.graph.parent_graph import build_parent_graph

# Build the parent graph once at import time
app_graph = build_parent_graph()

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Conversational flood-risk endpoint backed by the LangGraph parent graph.
    """
    # Thread-aware config for LangGraph
    config = {"configurable": {"thread_id": request.thread_id}}

    # Initial AgentState for this turn
    state = {
        "messages": [request.message],
        "lat": None,
        "lon": None,
        "date": None,
        "intent": None,
        "thread_id": request.thread_id,
        "predictions": None,
        "feature_importance": None,
        "chat_response": None,
        "pdf_url": None,
    }

    # Synchronous invoke (matching your REPL usage)
    result = app_graph.invoke(state, config=config)

    return ChatResponse(
        reply=result["chat_response"],
        pdf_url=result.get("pdf_url"),
        thread_id=request.thread_id,
    )

@router.get("/predict", response_model=PredictionResult)
async def predict(
    lat: float,
    lon: float,
    date: str = "2010-07-15",
    scenario: Scenario = Scenario.historical,
):
    """
    Run flood risk prediction for a single point and date.

    Example:
      /api/v1/predict?lat=25.6&lon=85.1&date=2010-07-15&scenario=historical
    """
    result = run_point_prediction(
        lat=lat,
        lon=lon,
        date=date,
        scenario=scenario.value,
    )
    return result


@router.get("/predict/summary", response_model=PredictionSummary)
async def predict_summary(
    lat: float,
    lon: float,
    date: str = "2010-07-15",
    scenario: Scenario = Scenario.historical,
):
    """
    Lightweight prediction endpoint: lat/lon/date/scenario + label/probability + top_features.
    """
    result = run_point_prediction(
        lat=lat,
        lon=lon,
        date=date,
        scenario=scenario.value,
    )
    pred = result["prediction"]

    return PredictionSummary(
        lat=result["lat"],
        lon=result["lon"],
        date=result["date"],
        scenario=result["scenario"],
        label=pred["label"],
        probability=pred["probability"],
        top_features=pred.get("top_features", []),
    )


@router.get("/predict/auto", response_model=PredictionSummary)
async def predict_auto(
    lat: float,
    lon: float,
    date: str,
):
    """
    Auto-select scenario based on date:
      - year <= 2014  -> historical
      - year > 2014   -> ssp245
    """
    scenario = choose_scenario_for_date(date)

    result = run_point_prediction(
        lat=lat,
        lon=lon,
        date=date,
        scenario=scenario,
    )
    pred = result["prediction"]

    return PredictionSummary(
        lat=result["lat"],
        lon=result["lon"],
        date=result["date"],
        scenario=result["scenario"],
        label=pred["label"],
        probability=pred["probability"],
        top_features=pred.get("top_features", []),
    )


@router.get("/predict/multi_auto", response_model=MultiScenarioPredictionSummary)
async def predict_multi_auto(
    lat: float,
    lon: float,
    date: str,
):
    """
    Auto multi-scenario comparison based on date.

    - year <= 2014  -> only 'historical'
    - year > 2014   -> 'ssp245' and 'ssp585'
    """
    from datetime import datetime

    year = datetime.fromisoformat(date).year

    if year <= 2014:
        scenarios: List[str] = ["historical"]
    else:
        scenarios = ["ssp245", "ssp585"]

    results: List[PredictionSummary] = []

    for sc in scenarios:
        result = run_point_prediction(
            lat=lat,
            lon=lon,
            date=date,
            scenario=sc,
        )
        pred = result["prediction"]

        results.append(
            PredictionSummary(
                lat=result["lat"],
                lon=result["lon"],
                date=result["date"],
                scenario=result["scenario"],
                label=pred["label"],
                probability=pred["probability"],
                top_features=pred.get("top_features", []),
            )
        )

    return MultiScenarioPredictionSummary(
        lat=lat,
        lon=lon,
        date=date,
        results=results,
    )



