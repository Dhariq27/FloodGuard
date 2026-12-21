"""Stage 2: Spatial feature engineering for FloodGuard ML.

Transforms harmonized 2015 Chennai Metro hotspot points and historical
flood-extent polygons into a metric coordinate system centered on Chennai
using the WGS84 local tangent-plane approximation (<0.1% distance error
within ~50 km of Chennai).

IMPORTANT LEAKAGE DESIGN:
- Feature groups are strictly separated in feature_manifest.json:
    1. core_geo: latitude, longitude, metric x_km / y_km
    2. historical_2005: derived ONLY from 2005 flood layers (10 years BEFORE 2015)
    3. same_event_2015_extent: derived from NRSC 2015 satellite extent
       (SAME flood event as the 2015 target labels — flagged for ablation testing!)
- NEM 2020 hotspots (hotspots_gcc_nem2020) are NOT used as features because
  they occur 5 years AFTER the 2015 labels (future/temporal leakage).
- No target encoding, no neighbour-label averages, and no 2015 point density
  features are computed globally here (to avoid train/test spatial leakage).
- Unavailable features (elevation, slope, drainage network, land use,
  continuous hourly rainfall, water levels) are NOT fabricated.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List, Dict, Any

import numpy as np
import pandas as pd
from shapely import wkb, Point, STRtree
from shapely.ops import transform, unary_union

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "datasets" / "processed"

# WGS84 ellipsoid parameters centered at Chennai (13.0827N, 80.2707E)
LAT0 = 13.0827
LON0 = 80.2707
WGS84_A = 6378137.0
WGS84_E2 = 0.00669437999014
PHI0 = math.radians(LAT0)
SIN_PHI0 = math.sin(PHI0)
M_PER_DEG_LAT = (math.pi / 180.0) * (WGS84_A * (1.0 - WGS84_E2)) / (
    (1.0 - WGS84_E2 * SIN_PHI0 ** 2) ** 1.5
)
N_CURV = WGS84_A / math.sqrt(1.0 - WGS84_E2 * SIN_PHI0 ** 2)
M_PER_DEG_LON = (math.pi / 180.0) * N_CURV * math.cos(PHI0)

SPATIAL_BLOCK_SIZE_M = 3000.0  # 3 km x 3 km spatial CV blocks
IDW_MAX_DIST_M = 5000.0        # Only borrow 2005 surveyed depth within 5 km


def to_meters_xy(lon, lat, z=None):
    """Project WGS84 lon/lat (optionally dropping Z) to local metric X/Y in meters."""
    return (lon - LON0) * M_PER_DEG_LON, (lat - LAT0) * M_PER_DEG_LAT


def load_metric_polygons(parquet_path: Path) -> tuple[list, np.ndarray]:
    """Load WKB polygons and project them to 2D metric geometries."""
    df = pd.read_parquet(parquet_path)
    geoms = [transform(to_meters_xy, wkb.loads(b)) for b in df["geometry"]]
    areas_km2 = np.array([g.area / 1e6 for g in geoms], dtype=float)
    return geoms, areas_km2


def compute_polygon_features(
    pts_x: np.ndarray,
    pts_y: np.ndarray,
    polys: list,
    poly_areas_km2: np.ndarray,
    prefix: str,
    radii_m: List[float],
) -> pd.DataFrame:
    """Compute exact containment, nearest-boundary distance, and buffer coverage %."""
    tree = STRtree(polys)
    n = len(pts_x)
    inside = np.zeros(n, dtype=int)
    dist_m = np.zeros(n, dtype=float)
    nearest_area_km2 = np.zeros(n, dtype=float)
    buffer_pcts: Dict[float, np.ndarray] = {r: np.zeros(n, dtype=float) for r in radii_m}

    for i in range(n):
        pt = Point(float(pts_x[i]), float(pts_y[i]))
        nearest_idx = int(tree.nearest(pt))
        nearest_geom = polys[nearest_idx]
        d = float(pt.distance(nearest_geom))
        dist_m[i] = d
        inside[i] = 1 if d == 0.0 else 0
        nearest_area_km2[i] = float(poly_areas_km2[nearest_idx])

        for r in radii_m:
            buf = pt.buffer(r, quad_segs=32)
            cand_idxs = tree.query(buf, predicate="intersects")
            if len(cand_idxs) == 0:
                buffer_pcts[r][i] = 0.0
            else:
                inter_geoms = [polys[int(idx)].intersection(buf) for idx in cand_idxs]
                merged = unary_union(inter_geoms)
                buffer_pcts[r][i] = round(100.0 * merged.area / buf.area, 3)

    data: Dict[str, Any] = {
        f"in_{prefix}": inside,
        f"dist_to_{prefix}_m": np.round(dist_m, 2),
        f"nearest_{prefix}_poly_area_km2": np.round(nearest_area_km2, 4),
    }
    for r in radii_m:
        data[f"{prefix}_area_{int(r)}m_pct"] = buffer_pcts[r]
    return pd.DataFrame(data)


def compute_hotspot_2005_features(
    pts_x: np.ndarray, pts_y: np.ndarray, irs_df: pd.DataFrame
) -> pd.DataFrame:
    """Compute distance, local counts, and IDW depth from 2005 surveyed flood points."""
    rx, ry = to_meters_xy(irs_df["longitude"].values, irs_df["latitude"].values)
    depths = irs_df["flood_depth"].values.astype(float)

    dx = pts_x[:, None] - rx[None, :]
    dy = pts_y[:, None] - ry[None, :]
    dmat = np.hypot(dx, dy)

    min_dist = dmat.min(axis=1)
    cnt_500 = (dmat <= 500.0).sum(axis=1)
    cnt_1000 = (dmat <= 1000.0).sum(axis=1)
    within_5km = (min_dist <= IDW_MAX_DIST_M).astype(int)

    # Inverse-distance-weighted mean depth of k=3 nearest 2005 flood points (only if <= 5 km)
    k = 3
    idw_depth = np.full(len(pts_x), np.nan, dtype=float)
    for i in range(len(pts_x)):
        if min_dist[i] <= IDW_MAX_DIST_M:
            nn_idx = np.argsort(dmat[i])[:k]
            nn_d = dmat[i, nn_idx]
            nn_z = depths[nn_idx]
            # Keep only neighbors within 5 km to prevent distant points distorting depth
            keep = nn_d <= IDW_MAX_DIST_M
            nn_d = nn_d[keep]
            nn_z = nn_z[keep]
            weights = 1.0 / np.maximum(nn_d, 25.0)  # 25 m floor avoids div-by-zero
            idw_depth[i] = float(np.sum(weights * nn_z) / np.sum(weights))

    return pd.DataFrame({
        "dist_to_hotspot_2005_m": np.round(min_dist, 2),
        "hotspot_2005_count_500m": cnt_500.astype(int),
        "hotspot_2005_count_1000m": cnt_1000.astype(int),
        "hotspot_2005_within_5km": within_5km,
        "hotspot_2005_idw_depth_k3": np.round(idw_depth, 3),
    })


def compute_nem2020_check(df_2015: pd.DataFrame) -> pd.DataFrame:
    """Measure spatial proximity between future NEM 2020 hotspots and 2015 points.

    NOTE: Purely for documentation & future validation planning — NOT model input!
    """
    nem = pd.read_parquet(PROCESSED_DIR / "hotspots_gcc_nem2020_clean.parquet")
    x15, y15 = to_meters_xy(df_2015["longitude"].values, df_2015["latitude"].values)
    x20, y20 = to_meters_xy(nem["longitude"].values, nem["latitude"].values)

    dmat = np.hypot(x20[:, None] - x15[None, :], y20[:, None] - y15[None, :])
    nn_idx = dmat.argmin(axis=1)
    nn_dist = dmat.min(axis=1)

    check = nem.copy()
    check["nearest_2015_id"] = df_2015.iloc[nn_idx]["record_id"].values
    check["nearest_2015_vuln_3class"] = df_2015.iloc[nn_idx]["vuln_3class"].values
    check["nearest_2015_dist_m"] = np.round(nn_dist, 1)
    check.to_csv(PROCESSED_DIR / "nem2020_reference_check.csv", index=False)
    return check


def main() -> None:
    df = pd.read_parquet(PROCESSED_DIR / "hotspots_2015_harmonized.parquet").copy()
    irs_pts = pd.read_parquet(PROCESSED_DIR / "hotspots_irs_2005_clean.parquet")

    # Project points to local metric coordinates (meters)
    pts_x, pts_y = to_meters_xy(df["longitude"].values, df["latitude"].values)
    df["x_km"] = np.round(pts_x / 1000.0, 4)
    df["y_km"] = np.round(pts_y / 1000.0, 4)

    # Spatial 3 km x 3 km block IDs for location-aware GroupKFold CV
    bx = np.floor(pts_x / SPATIAL_BLOCK_SIZE_M).astype(int)
    by = np.floor(pts_y / SPATIAL_BLOCK_SIZE_M).astype(int)
    df["spatial_block_3km"] = [f"blk_{x}_{y}" for x, y in zip(bx, by)]

    # 1. Historical 2005 flood extent features (strictly pre-event, no 2015 leakage)
    print("Computing 2005 IRS flood extent features...")
    polys_2005, areas_2005 = load_metric_polygons(PROCESSED_DIR / "irs_flood_extent_2005_clean.parquet")
    f_ext_2005 = compute_polygon_features(
        pts_x, pts_y, polys_2005, areas_2005, prefix="flood_2005", radii_m=[500, 1000, 2000]
    )

    # 2. Historical 2005 flood hotspot depth features (strictly pre-event)
    print("Computing 2005 IRS hotspot depth features...")
    f_pts_2005 = compute_hotspot_2005_features(pts_x, pts_y, irs_pts)

    # 3. Same-event 2015 NRSC flood extent features (tagged for ablation testing!)
    print("Computing 2015 NRSC flood extent features (same-event caution)...")
    polys_2015, areas_2015 = load_metric_polygons(PROCESSED_DIR / "nrsc_flood_extent_2015_clean.parquet")
    f_ext_2015 = compute_polygon_features(
        pts_x, pts_y, polys_2015, areas_2015, prefix="flood_2015", radii_m=[500, 1000]
    )

    out = pd.concat([df, f_ext_2005, f_pts_2005, f_ext_2015], axis=1)
    out.to_parquet(PROCESSED_DIR / "features_hotspots_2015.parquet", index=False)
    out.to_csv(PROCESSED_DIR / "features_hotspots_2015.csv", index=False)

    # Check future NEM 2020 alignment (validation-only reference)
    nem_check = compute_nem2020_check(out)

    # Save feature manifest as single source of truth for Stage 3 & FastAPI
    manifest = {
        "projection": {
            "type": "WGS84 local tangent plane (equirectangular with exact meridional/prime-vertical radii)",
            "origin_lat": LAT0,
            "origin_lon": LON0,
            "m_per_deg_lat": round(M_PER_DEG_LAT, 3),
            "m_per_deg_lon": round(M_PER_DEG_LON, 3),
            "spatial_block_size_m": SPATIAL_BLOCK_SIZE_M,
        },
        "target_candidates": {
            "vuln_3class": ["Low", "Medium", "High"],
            "vuln_binary": ["Low", "High"],
            "vuln_4class": ["Low", "Medium", "High", "Very High"],
        },
        "validation_groups": ["spatial_block_3km", "admin_area", "source_dataset"],
        "feature_groups": {
            "core_geo": ["latitude", "longitude", "x_km", "y_km"],
            "historical_2005_extent": list(f_ext_2005.columns),
            "historical_2005_hotspots": list(f_pts_2005.columns),
            "same_event_2015_extent_CAUTION": list(f_ext_2015.columns),
        },
        "recommended_feature_sets_for_stage3": {
            "set_A_strict_pre_event": (
                ["latitude", "longitude", "x_km", "y_km"]
                + list(f_ext_2005.columns)
                + list(f_pts_2005.columns)
            ),
            "set_B_with_2015_extent_ablation": (
                ["latitude", "longitude", "x_km", "y_km"]
                + list(f_ext_2005.columns)
                + list(f_pts_2005.columns)
                + list(f_ext_2015.columns)
            ),
        },
        "excluded_leakage_columns": [
            "inundation_level (GCC 2015: 1:1 with target)",
            "inundation_ft (GCC 2015: 1:1 with target)",
            "vhvul_ab5f, hvul_3to5f, mvul_2to3f, lvul_less2 (GCC 2015: binary flags of target)",
            "inundation text (Kancheepuram 2015: describes target depth)",
            "hotspots_gcc_nem2020 (future 2020 event — temporal leakage if used for 2015 labels)",
            "source_dataset / is_gcc_core (encodes municipality label-scale bias; DO NOT feed directly to model!)",
        ],
        "unavailable_features_not_fabricated": [
            "elevation_m (no DEM uploaded)",
            "slope_deg (no DEM uploaded)",
            "dist_to_water_body_m (no rivers/lakes layer uploaded)",
            "dist_to_drainage_m / drain_capacity (no stormwater drain layer uploaded)",
            "land_use / impervious_surface_pct (no land-cover layer uploaded)",
            "hourly_rainfall_1h_3h_6h (no continuous hourly rain series uploaded)",
            "water_level_m (no river/canal gauge time series uploaded)",
        ],
        "nem2020_reference_summary": {
            "total_points": int(len(nem_check)),
            "within_500m_of_2015_hotspot": int((nem_check["nearest_2015_dist_m"] <= 500).sum()),
            "within_1000m_of_2015_hotspot": int((nem_check["nearest_2015_dist_m"] <= 1000).sum()),
            "median_dist_to_2015_hotspot_m": round(float(nem_check["nearest_2015_dist_m"].median()), 1),
        },
        "missing_values_in_output": {
            k: int(v) for k, v in out.isna().sum().items() if int(v) > 0
        },
        "spatial_blocks_count": int(out["spatial_block_3km"].nunique()),
        "rows": int(len(out)),
    }

    with open(PROCESSED_DIR / "feature_manifest.json", "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print("Feature engineering complete.")
    print(f"  Output shape:         {out.shape}")
    print(f"  3 km spatial blocks:  {out['spatial_block_3km'].nunique()}")
    print(f"  2005 IDW depth nulls: {int(out['hotspot_2005_idw_depth_k3'].isna().sum())} (>5 km from any 2005 point)")
    print(f"  NEM 2020 within 1 km: {manifest['nem2020_reference_summary']['within_1000m_of_2015_hotspot']} / {len(nem_check)}")


if __name__ == "__main__":
    main()
