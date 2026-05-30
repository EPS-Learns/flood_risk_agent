from datetime import datetime
from typing import List

from fastapi import APIRouter

from app.api.schemas import (
    ChatRequest,
    ChatResponse,
    PredictRequest,
    PredictionSummary,
    MultiScenarioPredictionSummary,
)
from app.graph.parent_graph import app_graph
from app.services.ml.pipeline import run_point_prediction

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    config = {"configurable": {"thread_id": request.thread_id}}

    state = {
        "messages": [request.message],
        "thread_id": request.thread_id,
    }

    result = app_graph.invoke(state, config=config)

    return ChatResponse(
        reply=result.get("chat_response") or "",
        pdf_url=result.get("pdf_url"),
        thread_id=request.thread_id,
        lat=result.get("lat"),
        lon=result.get("lon"),
        date=result.get("date"),
    )


@router.post("/predict", response_model=MultiScenarioPredictionSummary)
async def predict(request: PredictRequest) -> MultiScenarioPredictionSummary:
    year = datetime.fromisoformat(request.date).year
    scenarios: List[str] = ["historical"] if year <= 2014 else ["ssp245", "ssp585"]

    results: List[PredictionSummary] = []

    for sc in scenarios:
        result = run_point_prediction(
            lat=request.lat,
            lon=request.lon,
            date=request.date,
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
        lat=request.lat,
        lon=request.lon,
        date=request.date,
        results=results,
    )
#working on 18th May 1 pm
# from datetime import datetime
# from typing import List

# from fastapi import APIRouter

# from app.api.schemas import (
#     ChatRequest,
#     ChatResponse,
#     PredictRequest,
#     PredictionSummary,
#     MultiScenarioPredictionSummary,
# )
# from app.graph.parent_graph import app_graph
# from app.services.ml.pipeline import run_point_prediction

# router = APIRouter()


# @router.post("/chat", response_model=ChatResponse)
# async def chat(request: ChatRequest) -> ChatResponse:
#     config = {"configurable": {"thread_id": request.thread_id}}

#     state = {
#         "messages": [request.message],
#         "thread_id": request.thread_id,
#     }

#     result = app_graph.invoke(state, config=config)

#     return ChatResponse(
#         reply=result["chat_response"],
#         pdf_url=result.get("pdf_url"),
#         thread_id=request.thread_id,
#     )


# @router.post("/predict", response_model=MultiScenarioPredictionSummary)
# async def predict(request: PredictRequest) -> MultiScenarioPredictionSummary:
#     year = datetime.fromisoformat(request.date).year
#     if year <= 2014:
#         scenarios: List[str] = ["historical"]
#     else:
#         scenarios = ["ssp245", "ssp585"]

#     results: List[PredictionSummary] = []

#     for sc in scenarios:
#         result = run_point_prediction(
#             lat=request.lat,
#             lon=request.lon,
#             date=request.date,
#             scenario=sc,
#         )
#         pred = result["prediction"]

#         results.append(
#             PredictionSummary(
#                 lat=result["lat"],
#                 lon=result["lon"],
#                 date=result["date"],
#                 scenario=result["scenario"],
#                 label=pred["label"],
#                 probability=pred["probability"],
#                 top_features=pred.get("top_features", []),
#             )
#         )

#     return MultiScenarioPredictionSummary(
#         lat=request.lat,
#         lon=request.lon,
#         date=request.date,
#         results=results,
#     )



#working on 18th May 1 pm
# from datetime import datetime
# from typing import List

# from fastapi import APIRouter

# from app.api.schemas import (
#     ChatRequest,
#     ChatResponse,
#     PredictRequest,
#     PredictionSummary,
#     MultiScenarioPredictionSummary,
# )
# from app.graph.parent_graph import app_graph
# from app.services.ml.pipeline import run_point_prediction


# router = APIRouter()


# @router.post("/chat", response_model=ChatResponse)
# async def chat(request: ChatRequest) -> ChatResponse:
#     """
#     Conversational flood-risk endpoint backed by the LangGraph parent graph.

#     - Accepts a natural-language question plus thread_id.
#     - Orchestrator parses lat/lon/date/intent.
#     - Flood Risk + Response subgraphs run and return a chat reply (+ optional PDF).
#     """
#     # Thread-aware config for LangGraph
#     config = {"configurable": {"thread_id": request.thread_id}}

#     # Initial AgentState for this turn
#     state = {
#         "messages": [request.message],
#         "lat": None,
#         "lon": None,
#         "date": None,
#         "intent": None,
#         "thread_id": request.thread_id,
#         "predictions": None,
#         "feature_importance": None,
#         "chat_response": None,
#         "pdf_url": None,
#     }

#     # Synchronous invoke (matches your REPL usage)
#     result = app_graph.invoke(state, config=config)

#     return ChatResponse(
#         reply=result["chat_response"],
#         pdf_url=result.get("pdf_url"),
#         thread_id=request.thread_id,
#     )


# @router.post("/predict", response_model=MultiScenarioPredictionSummary)
# async def predict(request: PredictRequest) -> MultiScenarioPredictionSummary:
#     """
#     Canonical programmatic prediction endpoint.

#     - Input: lat, lon, date (YYYY-MM-DD).
#     - If year <= 2014  -> runs 'historical' scenario.
#     - If year > 2014   -> runs 'ssp245' and 'ssp585' scenarios.
#     - Output: one or more PredictionSummary objects with label, probability, and top_features.
#     """
#     year = datetime.fromisoformat(request.date).year
#     if year <= 2014:
#         scenarios: List[str] = ["historical"]
#     else:
#         scenarios = ["ssp245", "ssp585"]

#     results: List[PredictionSummary] = []

#     for sc in scenarios:
#         result = run_point_prediction(
#             lat=request.lat,
#             lon=request.lon,
#             date=request.date,
#             scenario=sc,
#         )
#         pred = result["prediction"]

#         results.append(
#             PredictionSummary(
#                 lat=result["lat"],
#                 lon=result["lon"],
#                 date=result["date"],
#                 scenario=result["scenario"],
#                 label=pred["label"],
#                 probability=pred["probability"],
#                 top_features=pred.get("top_features", []),
#             )
#         )

#     return MultiScenarioPredictionSummary(
#         lat=request.lat,
#         lon=request.lon,
#         date=request.date,
#         results=results,
#     )