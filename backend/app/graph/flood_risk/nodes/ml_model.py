from typing import Dict, Any, List
from datetime import datetime

from app.graph.flood_risk.state import FloodRiskState
from app.graph.utils import traced
from app.services.ml.pipeline import run_point_prediction


@traced("flood_ml_model")
def ml_model_node(state: FloodRiskState) -> Dict[str, Any]:
    """
    Node that runs the ML model for scenarios determined by the date.

    Core logic (2014 as key):
      - year <= 2014  -> run only 'historical'
      - year > 2014   -> run 'ssp245' and 'ssp585'

    Input (from state):
      - lat (float)
      - lon (float)
      - date (str, ISO)
      - thread_id (str) for tracing
      - scenarios_to_run (optional): ignored for now, we derive from date

    Output (merged into state):
      - predictions: dict[scenario] -> {label, probability, top_features}
      - feature_importance: top_features list from one scenario
    """
    lat = state["lat"]
    lon = state["lon"]
    date_str = state["date"]

    year = datetime.fromisoformat(date_str).year

    if year <= 2014:
        scenarios: List[str] = ["historical"]
    else:
        scenarios = ["ssp245", "ssp585"]

    predictions: Dict[str, Any] = {}

    for scenario in scenarios:
        result = run_point_prediction(
            lat=lat,
            lon=lon,
            date=date_str,
            scenario=scenario,
        )
        pred = result["prediction"]
        predictions[scenario] = {
            "label": pred["label"],
            "probability": pred["probability"],
            "top_features": pred.get("top_features", []),
        }

    # Take feature_importance from the first scenario we ran
    first_scenario = scenarios[0]
    feature_importance = predictions[first_scenario].get("top_features", [])

    return {
        "predictions": predictions,
        "feature_importance": feature_importance,
    }