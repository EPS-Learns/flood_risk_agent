from typing import Dict, Any, List, Tuple

import pandas as pd

from .model_loader import get_model, get_feature_importances
from .sanitizer import sanitize_features


def _rank_features_by_importance(
    clean_features: Dict[str, Any],
    importances: Dict[str, float],
    top_k: int = 5,
) -> List[Dict[str, Any]]:
    """
    Create a ranked list of features with their value and global importance.
    This is a simple global-importance view, not per-instance SHAP.
    """
    items: List[Tuple[str, float]] = sorted(
        importances.items(), key=lambda kv: kv[1], reverse=True
    )

    ranked: List[Dict[str, Any]] = []
    for name, score in items[:top_k]:
        ranked.append(
            {
                "name": name,
                "value": clean_features.get(name),
                "importance": score,
            }
        )
    return ranked


def predict_proba_single(feature_dict: Dict[str, Any]) -> float:
    """
    Convenience function that returns only the positive-class probability.
    """
    model = get_model()

    clean = sanitize_features(feature_dict)
    df = pd.DataFrame([clean])

    proba = model.predict_proba(df)
    return float(proba[0, 1])


def predict_flood_risk(feature_dict: Dict[str, Any]) -> Dict[str, Any]:
    """
    Higher-level wrapper that returns:
      - label
      - probability
      - raw_proba
      - top_features: list of {name, value, importance}
    """
    model = get_model()

    clean = sanitize_features(feature_dict)
    df = pd.DataFrame([clean])

    proba = model.predict_proba(df)[0]
    positive_proba = float(proba[1])
    label = int(model.predict(df)[0])

    importances = get_feature_importances()
    top_features = _rank_features_by_importance(clean, importances, top_k=5)

    return {
        "label": label,
        "probability": positive_proba,
        "raw_proba": proba.tolist(),
        "top_features": top_features,
    }