from typing import TypedDict, Optional, List, Dict, Any

class FloodRiskState(TypedDict, total=False):
    lat: float
    lon: float
    date: str
    thread_id: str
    scenarios_to_run: List[str]
    static_features: Optional[Dict[str, Any]]
    cmip6_hist: Optional[Dict[str, Any]]
    cmip6_ssp245: Optional[Dict[str, Any]]
    cmip6_ssp585: Optional[Dict[str, Any]]
    predictions: Optional[Dict[str, Any]]
    feature_importance: Optional[List[Dict[str, Any]]]