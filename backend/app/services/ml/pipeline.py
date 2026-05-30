from typing import Dict, Any

import ee

from app.core.config import settings
from app.services.gee.static import extract_static_features
from app.services.gee.cmip6 import extract_cmip6_features
from app.services.ml.predictor import predict_flood_risk


def run_point_prediction(lat: float, lon: float, date: str,
                         scenario: str = "historical") -> Dict[str, Any]:
    """
    High-level helper that:
      1) Extracts static features from GEE for (lat, lon)
      2) Extracts CMIP6 climate features for (lat, lon, date, scenario)
      3) Merges them
      4) Runs the XGBoost model to get label + probabilities
    """
    # Ensure GEE is initialized (safe to call multiple times)
    try:
        ee.Initialize(project=settings.EE_PROJECT)
    except Exception:
        ee.Authenticate()
        ee.Initialize(project=settings.EE_PROJECT)

    static_feats = extract_static_features(lat=lat, lon=lon)
    cmip6_feats = extract_cmip6_features(lat=lat, lon=lon, date=date, scenario=scenario)

    all_feats = {**static_feats, **cmip6_feats}

    pred = predict_flood_risk(all_feats)

    return {
        "lat": lat,
        "lon": lon,
        "date": date,
        "scenario": scenario,
        "features": all_feats,
        "prediction": pred,
    }