from typing import Dict, Any


# For now, we only include the static features we know.
# We will extend this list later with CMIP6 / rolling precip, etc.
EXPECTED_FEATURES = [
    "elev_merit_m",
    "rel_elev_500m_m",
    "FloodZone_GFPLAIN",
    "soil_texture_usda_0_10cm",
    "lc_worldcover_2021",
    "dist_water_m",
    "t2m_daily_mean_K",
    "d2m_daily_K",
    "ppt_mean_1_7d",
    "ppt_mean_8_30d",
    "ppt_mean_31_60d",
    "ppt_mean_61_120d",
]

def sanitize_features(raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    Take a raw feature dict and produce a dict limited to EXPECTED_FEATURES.
    Missing features are left out for now; later we may fill with defaults.
    """
    clean: Dict[str, Any] = {}

    for name in EXPECTED_FEATURES:
        if name in raw:
            clean[name] = raw[name]
        # else: we leave it missing for now (may cause model error), and
        # will later decide sensible defaults / imputations.

    return clean