from typing import Optional, List, Dict, Any
from enum import Enum

from pydantic import BaseModel


# --- Shared enums (keep if you still use Scenario elsewhere) ---

class Scenario(str, Enum):
    historical = "historical"
    ssp245 = "ssp245"
    ssp585 = "ssp585"


# --- Chat API schemas ---

class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default"


class ChatResponse(BaseModel):
    reply: str
    pdf_url: Optional[str] = None
    thread_id: str
    lat: Optional[float] = None
    lon: Optional[float] = None
    date: Optional[str] = None


# --- Trace / observability schemas ---

class TraceEvent(BaseModel):
    run_id: str
    node: str
    status: str
    timestamp: float


class TraceResponse(BaseModel):
    events: List[TraceEvent]


# --- Prediction API schemas ---

class PredictRequest(BaseModel):
    """
    Request body for POST /predict.

    Single point in time:
      - lat, lon in decimal degrees
      - date as YYYY-MM-DD string
    """
    lat: float
    lon: float
    date: str  # "YYYY-MM-DD"


class PredictionResult(BaseModel):
    """
    Full raw result (keep if you still use it in internal tools).
    """
    lat: float
    lon: float
    date: str
    scenario: str
    features: Dict[str, Any]
    prediction: Dict[str, Any]


class PredictionSummary(BaseModel):
    """
    Lightweight summary for a single scenario:
      - label: Low / Medium / High (or int) from the model
      - probability: model probability for positive/high-risk class
      - top_features: ordered list of main drivers
    """
    lat: float
    lon: float
    date: str
    scenario: str
    label: int  # keep int here to match your existing pipeline
    probability: float
    top_features: List[Dict[str, Any]]


class MultiScenarioPredictionSummary(BaseModel):
    """
    Response for POST /predict.

    - lat, lon, date: the requested point
    - results: one or more PredictionSummary entries:
        * ['historical'] if year <= 2014
        * ['ssp245', 'ssp585'] if year > 2014
    """
    lat: float
    lon: float
    date: str
    results: List[PredictionSummary]



# WORKING ON 16th MAY 2 PM
# from typing import Optional, List, Dict, Any
# from enum import Enum

# from pydantic import BaseModel


# class Scenario(str, Enum):
#     historical = "historical"
#     ssp245 = "ssp245"
#     ssp585 = "ssp585"


# class ChatRequest(BaseModel):
#     message: str
#     thread_id: str = "default"


# class ChatResponse(BaseModel):
#     reply: str
#     pdf_url: Optional[str] = None
#     thread_id: str


# class TraceEvent(BaseModel):
#     run_id: str
#     node: str
#     status: str
#     timestamp: float


# class TraceResponse(BaseModel):
#     events: List[TraceEvent]


# class PredictionResult(BaseModel):
#     lat: float
#     lon: float
#     date: str
#     scenario: str
#     features: Dict[str, Any]
#     prediction: Dict[str, Any]


# class PredictionSummary(BaseModel):
#     lat: float
#     lon: float
#     date: str
#     scenario: str
#     label: int
#     probability: float
#     top_features: List[Dict[str, Any]]

# class MultiScenarioPredictionSummary(BaseModel):
#     lat: float
#     lon: float
#     date: str
#     results: List[PredictionSummary]