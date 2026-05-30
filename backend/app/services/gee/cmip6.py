from typing import Dict, Any

import ee
import pandas as pd
import numpy as np


MODEL_NAME = "ACCESS-CM2"  # same default as your script


def choose_scenario_for_date(date_str: str) -> str:
    """
    Decide whether a given date should use 'historical' or a future SSP scenario.

    Rule (matching your earlier logic and CMIP6 design):
      - year <= 2014  -> 'historical'
      - year > 2014   -> 'ssp245' (default future scenario for now)
    """
    date = pd.to_datetime(date_str)
    if date.year <= 2014:
        return "historical"
    else:
        return "ssp245"


def _fetch_cmip6_series(
    lat: float,
    lon: float,
    start_date: str,
    end_date: str,
    scenario: str,
) -> pd.DataFrame:
    """
    Fetch raw daily CMIP6 data (tas, hurs, pr) for a single point and date range.
    Returns a DataFrame with columns: date, tas, hurs, pr.
    """
    point = ee.Geometry.Point(lon, lat)

    col = (
        ee.ImageCollection("NASA/GDDP-CMIP6")
        .filterDate(start_date, end_date)
        .filter(ee.Filter.eq("model", MODEL_NAME))
        .filter(ee.Filter.eq("scenario", scenario))
        .select(["tas", "hurs", "pr"])
    )

    size = col.size().getInfo()
    if size == 0:
        raise ValueError(
            f"Empty CMIP6 collection for model={MODEL_NAME}, "
            f"scenario={scenario}, dates={start_date} to {end_date}"
        )

    # GDDP is 0.25 degrees; 27830 ~ 0.25 degree in meters.
    raw = col.getRegion(point, 27830).getInfo()

    if len(raw) <= 1:
        raise ValueError("GEE returned empty CMIP6 data for this point.")

    df = pd.DataFrame(raw[1:], columns=raw[0])

    # Parse date and numeric fields
    df["date"] = pd.to_datetime(df["time"], unit="ms").dt.date.astype(str)
    df["tas"] = pd.to_numeric(df.get("tas"), errors="coerce")
    df["hurs"] = pd.to_numeric(df.get("hurs"), errors="coerce")
    df["pr"] = pd.to_numeric(df.get("pr"), errors="coerce")

    # Drop rows with NaN precip
    df = df.dropna(subset=["pr"])
    if df.empty:
        raise ValueError("All CMIP6 precipitation values are NaN after parsing.")

    # Convert precip from kg m-2 s-1 to mm/day
    seconds_per_day = 86400.0
    df["precip"] = df["pr"] * seconds_per_day

    # Temperature / dewpoint as in your script
    TC = df["tas"] - 273.15
    RH = df["hurs"].clip(lower=1.0, upper=100.0)

    a = 17.62
    b = 243.12
    alpha = np.log(RH / 100.0) + (a * TC) / (b + TC)
    TdC = (b * alpha) / (a - alpha)

    df["t2m_daily_mean_K"] = df["tas"]
    df["d2m_daily_K"] = TdC + 273.15

    return df[["date", "t2m_daily_mean_K", "d2m_daily_K", "precip"]]


def _add_rolling_precip(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute rolling mean precipitation over backward-looking windows:
      - 1–7 days
      - 8–30 days
      - 31–60 days
      - 61–120 days
    """
    df = df.sort_values("date").reset_index(drop=True)

    # Basic 7, 30, 60, 120 day rolling means
    roll_7 = df["precip"].rolling(window=7, min_periods=1).mean()
    roll_30 = df["precip"].rolling(window=30, min_periods=1).mean()
    roll_60 = df["precip"].rolling(window=60, min_periods=1).mean()
    roll_120 = df["precip"].rolling(window=120, min_periods=1).mean()

    df["ppt_mean_1_7d"] = roll_7
    df["ppt_mean_8_30d"] = roll_30 - roll_7
    df["ppt_mean_31_60d"] = roll_60 - roll_30
    df["ppt_mean_61_120d"] = roll_120 - roll_60

    return df


def extract_cmip6_features(
    lat: float,
    lon: float,
    date: str,
    scenario: str = "historical",
) -> Dict[str, Any]:
    """
    Extract CMIP6 climate features for a single point and date.

    Returns a dict with keys:
      - t2m_daily_mean_K
      - d2m_daily_K
      - ppt_mean_1_7d
      - ppt_mean_8_30d
      - ppt_mean_31_60d
      - ppt_mean_61_120d
    """
    # Need 120-day window before target date to compute rolling means.
    target = pd.to_datetime(date)
    start = (target - pd.Timedelta(days=120)).strftime("%Y-%m-%d")
    end = (target + pd.Timedelta(days=1)).strftime("%Y-%m-%d")

    df = _fetch_cmip6_series(lat, lon, start, end, scenario=scenario)
    df = _add_rolling_precip(df)

    # Pick the row corresponding to the target date
    row = df[df["date"] == date]
    if row.empty:
        raise ValueError(f"No CMIP6 data for date {date} at this point.")

    r = row.iloc[0]

    return {
        "t2m_daily_mean_K": float(r["t2m_daily_mean_K"]),
        "d2m_daily_K": float(r["d2m_daily_K"]),
        "ppt_mean_1_7d": float(r["ppt_mean_1_7d"]),
        "ppt_mean_8_30d": float(r["ppt_mean_8_30d"]),
        "ppt_mean_31_60d": float(r["ppt_mean_31_60d"]),
        "ppt_mean_61_120d": float(r["ppt_mean_61_120d"]),
    }


def extract_cmip6_features_auto(lat: float, lon: float, date: str) -> Dict[str, Any]:
    """
    Wrapper that chooses 'historical' vs 'ssp245' based on the date year.

    - year <= 2014  -> historical
    - year > 2014   -> ssp245
    """
    scenario = choose_scenario_for_date(date)
    return extract_cmip6_features(lat=lat, lon=lon, date=date, scenario=scenario)