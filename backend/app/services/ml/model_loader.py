from pathlib import Path
from typing import Any, Dict

import joblib

from app.core.config import settings


_model_cache: Any = None


def get_model():
    """
    Load the XGBoost model from disk once and cache it in memory.
    """
    global _model_cache
    if _model_cache is not None:
        return _model_cache

    model_path = Path(settings.MODEL_PATH)

    if not model_path.is_absolute():
        # Interpret relative path from backend/ directory
        backend_root = Path(__file__).resolve().parents[3]  # points to backend/
        model_path = backend_root / model_path

    if not model_path.exists():
        raise FileNotFoundError(f"Model file not found at: {model_path}")

    _model_cache = joblib.load(model_path)
    return _model_cache


def get_feature_importances() -> Dict[str, float]:
    """
    Return a mapping feature_name -> importance based on the underlying estimator.

    Assumes:
      - The pipeline's last step is an estimator with `feature_importances_`
      - It uses the sanitized feature order from EXPECTED_FEATURES.
    """
    model = get_model()

    # If it's a pipeline, get the final estimator
    if hasattr(model, "steps"):
        estimator = model.steps[-1][1]
    else:
        estimator = model

    if not hasattr(estimator, "feature_importances_"):
        raise AttributeError(
            "Underlying estimator has no feature_importances_ attribute."
        )

    importances = estimator.feature_importances_

    # For now we assume the order matches sanitize_features' EXPECTED_FEATURES.
    from app.services.ml.sanitizer import EXPECTED_FEATURES

    if len(importances) != len(EXPECTED_FEATURES):
        n = min(len(importances), len(EXPECTED_FEATURES))
        pairs = zip(EXPECTED_FEATURES[:n], importances[:n])
    else:
        pairs = zip(EXPECTED_FEATURES, importances)

    return {name: float(imp) for name, imp in pairs}