from typing import Dict, Any

import ee


def get_merit_stack() -> ee.Image:
    """
    Elevation + relative elevation at 500m using MERIT DEM.
    Ported from your original getmeritstack() function.
    """
    merit = ee.Image("MERIT/DEM/v1_0_3").select("dem")
    merit_abs = merit.rename("elev_merit_m")

    radius_m = 500.0
    pixel = 90.0
    kernel_radius_px = int(radius_m / pixel)

    kernel_500m = ee.Kernel.circle(
        radius=kernel_radius_px,
        units="pixels",
        normalize=True,
    )

    merit_mean_500m = merit.reduceNeighborhood(
        reducer=ee.Reducer.mean(),
        kernel=kernel_500m,
    )

    # Note the "_m" suffix to match the model's expected column
    rel_elev_500m = merit.subtract(merit_mean_500m).rename("rel_elev_500m_m")

    return merit_abs.addBands(rel_elev_500m)


def get_flood_zone_image() -> ee.Image:
    """
    Flood Zone Classification (GFPLAIN250).
    Ported from your original getfloodzoneimage().
    """
    return (
        ee.ImageCollection("projects/sat-io/open-datasets/GFPLAIN250")
        .mosaic()
        .select(0)
        .rename("FloodZone_GFPLAIN")
    )


def get_soil_texture_image() -> ee.Image:
    """
    Soil Texture USDA 0-10cm.
    Ported from your original getsoiltextureimage().
    """
    return (
        ee.Image("OpenLandMap/SOL/SOL_TEXTURE-CLASS_USDA-TT_M/v02")
        .select("b0")
        .rename("soil_texture_usda_0_10cm")
    )


def get_landcover_image() -> ee.Image:
    """
    Land Cover ESA WorldCover 2021.
    Ported from your original getlcimage().
    """
    return (
        ee.ImageCollection("ESA/WorldCover/v200")
        .first()
        .select("Map")
        .rename("lc_worldcover_2021")
    )


def get_water_distance_image() -> ee.Image:
    """
    Distance to water (meters) using Copernicus GSW occurrence.

    Adapted from your original buildwaterdistanceimage() logic:
      - use JRC GSW occurrence band
      - threshold to water mask
      - fastDistanceTransform in pixels
      - multiply by SCALE (30 m) to get meters
    """
    gsw = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence")
    water_mask = gsw.gt(0)

    dist_px = water_mask.fastDistanceTransform().sqrt()

    SCALE = 30.0
    dist_water_m = dist_px.multiply(SCALE).rename("dist_water_m")

    return dist_water_m


def extract_static_features(lat: float, lon: float) -> Dict[str, Any]:
    """
    Extract static raster features for a single point (lat, lon).
    Returns a flat dict of feature_name -> value.

    Features:
      - elev_merit_m
      - rel_elev_500m_m
      - FloodZone_GFPLAIN
      - soil_texture_usda_0_10cm
      - lc_worldcover_2021
      - dist_water_m
    """
    point = ee.Geometry.Point(lon, lat)

    # Build a single multi-band image
    merit = get_merit_stack()
    flood = get_flood_zone_image()
    soil = get_soil_texture_image()
    lc = get_landcover_image()
    water = get_water_distance_image()

    image = merit.addBands([flood, soil, lc, water])

    # MERIT is ~90m, GFPLAIN ~250m, WorldCover ~10m, GSW ~30m.
    # Use 90 m as a reasonable compromise.
    scale = 90

    # reduceRegion at the point
    result = image.reduceRegion(
        reducer=ee.Reducer.first(),
        geometry=point,
        scale=scale,
        bestEffort=True,
        maxPixels=1_000_000,
    )

    values = result.getInfo()

    if values is None:
        raise ValueError("No static feature values returned for this location.")

    # Ensure plain Python numeric types
    return {k: float(v) if isinstance(v, (int, float)) else v for k, v in values.items()}