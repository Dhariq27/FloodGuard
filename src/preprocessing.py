"""Stage 2: Data preprocessing and harmonization for FloodGuard ML.

Reads raw datasets from datasets/raw/, cleans known data quality issues,
harmonizes the 2015 Greater Chennai Metro hotspot datasets, prepares
historical 2005 / NEM 2020 reference layers, and cleans the three rainfall
datasets for the separate rule-based rainfall severity layer.

NOTE: This script does NOT fabricate flood/no-flood labels, does NOT invent
missing features (elevation, drainage, land-use), and does NOT train a model.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any

import numpy as np
import pandas as pd
from shapely import wkb
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "datasets" / "raw"
PROCESSED_DIR = ROOT / "datasets" / "processed"
REPORTS_DIR = ROOT / "reports"

# Greater Chennai Metro bounding box used to filter clear geocoding errors
# and distant western Tiruvallur (Pallipet) points outside the metro footprint.
METRO_LAT_MIN = 12.50
METRO_LAT_MAX = 13.70
METRO_LON_MIN = 79.50
METRO_LON_MAX = 80.50


def normalize_vuln_4(val: Any) -> str:
    """Normalize raw vulnerability strings across municipalities to 4 tiers."""
    s = str(val).strip().lower()
    if "very high" in s:
        return "Very High"
    if "high" in s:
        return "High"
    if "medium" in s:
        return "Medium"
    if "low" in s:
        return "Low"
    raise ValueError(f"Unrecognized vulnerability label: {val!r}")


def map_vuln_3(vuln_4: str) -> str:
    """Map 4-tier labels into 3 classes by merging Very High -> High."""
    if vuln_4 in ("High", "Very High"):
        return "High"
    return vuln_4


def map_vuln_binary(vuln_4: str) -> Any:
    """Map 4-tier labels into binary (Low vs High); Medium becomes NaN."""
    if vuln_4 == "Low":
        return "Low"
    if vuln_4 in ("High", "Very High"):
        return "High"
    return np.nan


def repair_wkb_geometry(wkb_bytes: bytes) -> tuple[bytes, bool]:
    """Validate WKB geometry and repair invalid rings if needed."""
    geom = wkb.loads(wkb_bytes)
    repaired = False
    if not geom.is_valid:
        geom = make_valid(geom)
        repaired = True
    return wkb.dumps(geom), repaired


def clean_hotspots_2015() -> tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """Harmonize GCC, Kancheepuram, and Tiruvallur 2015 hotspot datasets."""
    gcc = pd.read_parquet(RAW_DIR / "hotspots_gcc_2015.parquet")
    kan = pd.read_parquet(RAW_DIR / "hotspots_kancheepuram_2015.parquet")
    tir = pd.read_parquet(RAW_DIR / "hotspots_tiruvallur_2015.parquet")

    # Separate out-of-metro Tiruvallur records (4 geocoding errors + 4 Pallipet)
    in_metro_mask = (
        tir["latitude"].between(METRO_LAT_MIN, METRO_LAT_MAX)
        & tir["longitude"].between(METRO_LON_MIN, METRO_LON_MAX)
    )
    excluded_tir = tir.loc[~in_metro_mask].copy()
    excluded_tir["exclusion_reason"] = np.where(
        excluded_tir["latitude"] < 12.55,
        "geocoding_error_outside_region",
        "outside_metro_bbox_western_tiruvallur_pallipet",
    )
    tir_clean = tir.loc[in_metro_mask].copy()

    # Build harmonized table — deliberately EXCLUDE target-encoding leakage columns
    # (inundation_level, inundation_ft, vhvul_ab5f, hvul_3to5f, mvul_2to3f, lvul_less2, inundation text)
    gcc_h = pd.DataFrame({
        "record_id": [f"gcc2015_{i}" for i in gcc["id"]],
        "source_dataset": "hotspots_gcc_2015",
        "event_year": 2015,
        "admin_area": [f"GCC_Zone_{int(z):02d}" for z in gcc["zone"]],
        "sub_area": [f"Ward_{int(w):03d}" if int(w) > 0 else "Ward_Unknown" for w in gcc["ward"]],
        "location_name": gcc["location"].astype(str).str.strip(),
        "latitude": gcc["latitude"].astype(float),
        "longitude": gcc["longitude"].astype(float),
        "vuln_raw": gcc["vulnerability"].astype(str).str.strip(),
        "is_gcc_core": 1,
    })

    kan_h = pd.DataFrame({
        "record_id": [f"kan2015_{i}" for i in kan["id"]],
        "source_dataset": "hotspots_kancheepuram_2015",
        "event_year": 2015,
        "admin_area": "Kanch_" + kan["taluka"].astype(str).str.strip(),
        "sub_area": kan["name_region"].astype(str).str.strip(),
        "location_name": kan["details"].astype(str).str.strip(),
        "latitude": kan["latitude"].astype(float),
        "longitude": kan["longitude"].astype(float),
        "vuln_raw": kan["vulnerability"].astype(str).str.strip(),
        "is_gcc_core": 0,
    })

    tir_h = pd.DataFrame({
        "record_id": [f"tir2015_{i}" for i in tir_clean["id"]],
        "source_dataset": "hotspots_tiruvallur_2015",
        "event_year": 2015,
        "admin_area": "Tiruv_" + tir_clean["name"].astype(str).str.strip(),
        "sub_area": tir_clean["name_municipality"].astype(str).str.strip().str.replace(r"\s+", " ", regex=True),
        "location_name": tir_clean["details"].astype(str).str.strip(),
        "latitude": tir_clean["latitude"].astype(float),
        "longitude": tir_clean["longitude"].astype(float),
        "vuln_raw": tir_clean["vulnerability"].astype(str).str.strip(),
        "is_gcc_core": 0,
    })

    df = pd.concat([gcc_h, kan_h, tir_h], ignore_index=True)

    # Check exact full duplicates (none expected) and coordinate rounding clusters
    exact_dups = int(df.duplicated(subset=["source_dataset", "location_name", "latitude", "longitude"]).sum())

    # Harmonize target labels
    df["vuln_4class"] = df["vuln_raw"].apply(normalize_vuln_4)
    df["vuln_3class"] = df["vuln_4class"].apply(map_vuln_3)
    df["vuln_binary"] = df["vuln_4class"].apply(map_vuln_binary)

    # Round coordinates to 6 decimals (~0.11 m) to detect collapsed geocoded centroids
    df["coord_key"] = (
        df["latitude"].round(6).astype(str) + "_" + df["longitude"].round(6).astype(str)
    )
    coord_stats = (
        df.groupby("coord_key")["vuln_3class"]
        .agg(coord_cluster_size="size", unique_3class_at_coord="nunique")
        .reset_index()
    )
    df = df.merge(coord_stats, on="coord_key", how="left")
    df["has_conflicting_3class_at_coord"] = (df["unique_3class_at_coord"] > 1).astype(int)
    df["is_collapsed_centroid"] = (df["coord_cluster_size"] > 1).astype(int)

    # Create a clean flag marking rows that are NOT part of a conflicting coordinate centroid
    # (kept as a column so Stage 3 can test sensitivity with vs. without ambiguous centroids)
    df["is_clean_nonconflicting_coord"] = (df["has_conflicting_3class_at_coord"] == 0).astype(int)

    # Save cleaned outputs
    df.drop(columns=["coord_key"]).to_parquet(
        PROCESSED_DIR / "hotspots_2015_harmonized.parquet", index=False
    )
    df.drop(columns=["coord_key"]).to_csv(
        PROCESSED_DIR / "hotspots_2015_harmonized.csv", index=False
    )
    excluded_tir.drop(columns=["geometry"]).to_csv(
        PROCESSED_DIR / "hotspots_tiruvallur_2015_excluded.csv", index=False
    )

    audit = {
        "input_counts": {
            "gcc_2015": int(len(gcc)),
            "kancheepuram_2015": int(len(kan)),
            "tiruvallur_2015": int(len(tir)),
        },
        "excluded_tiruvallur_count": int(len(excluded_tir)),
        "excluded_tiruvallur_breakdown": excluded_tir["exclusion_reason"].value_counts().to_dict(),
        "harmonized_total_rows": int(len(df)),
        "exact_source_name_coord_duplicates": exact_dups,
        "rows_in_collapsed_centroids": int(df["is_collapsed_centroid"].sum()),
        "unique_collapsed_centroid_locations": int(
            df.loc[df["is_collapsed_centroid"] == 1, "coord_key"].nunique()
        ),
        "rows_with_conflicting_3class_at_same_coord": int(
            df["has_conflicting_3class_at_coord"].sum()
        ),
        "unique_conflicting_coord_locations": int(
            df.loc[df["has_conflicting_3class_at_coord"] == 1, "coord_key"].nunique()
        ),
        "missing_values": df.drop(columns=["coord_key"]).isna().sum().to_dict(),
        "class_distribution_4class": df["vuln_4class"].value_counts().to_dict(),
        "class_distribution_3class": df["vuln_3class"].value_counts().to_dict(),
        "class_distribution_binary_excl_medium": df["vuln_binary"].dropna().value_counts().to_dict(),
        "crosstab_source_vs_3class": (
            pd.crosstab(df["source_dataset"], df["vuln_3class"]).to_dict()
        ),
        "crosstab_source_vs_4class": (
            pd.crosstab(df["source_dataset"], df["vuln_4class"]).to_dict()
        ),
    }
    return df, excluded_tir, audit


def clean_reference_layers() -> Dict[str, Any]:
    """Clean 2005 historical flood layers and NEM 2020 validation layer."""
    # 1. IRS 2005 flood hotspots (point depths)
    irs_pts = pd.read_parquet(RAW_DIR / "hotspots_irs_2005.parquet").copy()
    irs_pts["location_clean"] = irs_pts["location"].fillna("Unknown").astype(str).str.strip()
    irs_pts["record_id"] = [f"irs2005_{i}" for i in irs_pts["id"]]
    irs_pts_out = irs_pts[
        ["record_id", "location_clean", "flood_depth", "latitude", "longitude"]
    ].copy()
    irs_pts_out.to_parquet(PROCESSED_DIR / "hotspots_irs_2005_clean.parquet", index=False)

    # 2. GCC NEM 2020 hotspots (presence-only — reserved for future temporal validation!)
    nem = pd.read_parquet(RAW_DIR / "hotspots_gcc_nem2020.parquet").copy()
    nem["name_clean"] = nem["name"].astype(str).str.strip()
    nem_dups = int(nem.duplicated(subset=["name_clean", "latitude", "longitude"]).sum())
    nem["record_id"] = [f"nem2020_{i}" for i in nem["id"]]
    nem_out = nem[["record_id", "name_clean", "latitude", "longitude"]].copy()
    nem_out.to_parquet(PROCESSED_DIR / "hotspots_gcc_nem2020_clean.parquet", index=False)

    # 3. Flood extent polygons (validate & repair invalid geometries)
    nrsc = pd.read_parquet(RAW_DIR / "nrsc_flood_extent_2015.parquet").copy()
    nrsc_repaired_pairs = [repair_wkb_geometry(b) for b in nrsc["geometry"]]
    nrsc["geometry"] = [p[0] for p in nrsc_repaired_pairs]
    nrsc_repaired_n = sum(1 for p in nrsc_repaired_pairs if p[1])
    nrsc.to_parquet(PROCESSED_DIR / "nrsc_flood_extent_2015_clean.parquet", index=False)

    irs_ext = pd.read_parquet(RAW_DIR / "irs_flood_extent_2005.parquet").copy()
    irs_repaired_pairs = [repair_wkb_geometry(b) for b in irs_ext["geometry"]]
    irs_ext["geometry"] = [p[0] for p in irs_repaired_pairs]
    irs_repaired_n = sum(1 for p in irs_repaired_pairs if p[1])
    irs_ext.to_parquet(PROCESSED_DIR / "irs_flood_extent_2005_clean.parquet", index=False)

    return {
        "hotspots_irs_2005_rows": int(len(irs_pts_out)),
        "hotspots_irs_2005_missing_location_filled": int(irs_pts["location"].isna().sum()),
        "hotspots_gcc_nem2020_rows": int(len(nem_out)),
        "hotspots_gcc_nem2020_exact_dups": nem_dups,
        "nrsc_flood_extent_2015_rows": int(len(nrsc)),
        "nrsc_flood_extent_2015_geometries_repaired": nrsc_repaired_n,
        "irs_flood_extent_2005_rows": int(len(irs_ext)),
        "irs_flood_extent_2005_geometries_repaired": irs_repaired_n,
    }


def clean_rainfall_datasets() -> Dict[str, Any]:
    """Clean gcc_rain_gauge_panel, srg_rain, and POWER_Point_Daily independently."""
    # 1. GCC automatic rain gauge panel (Aug 2021 - Dec 2023 active readings)
    gcc = pd.read_parquet(RAW_DIR / "gcc_rain_gauge_panel.parquet").copy()
    gcc_clean = pd.DataFrame({
        "date": pd.to_datetime(gcc["obs_date"]).dt.normalize(),
        "station_id": gcc["argid"].astype(str).str.strip(),
        "station_name": gcc["zone_name"].astype(str).str.strip(),
        "zone_no": gcc["zone_no"].astype(int),
        "rainfall_1h_snapshot_mm": gcc["rainfall_mm"].astype(float),
        "rainfall_24h_mm": gcc["rainfall_24h_mm"].astype(float),
        "source": "gcc_rain_gauge_panel",
    })
    gcc_dups = int(gcc_clean.duplicated(subset=["date", "station_id"]).sum())
    gcc_clean = gcc_clean.drop_duplicates(subset=["date", "station_id"])
    # Keep only rows with non-null 24h rainfall for threshold estimation,
    # while saving the full cleaned panel for transparency.
    gcc_clean.to_parquet(PROCESSED_DIR / "rainfall_gcc_clean.parquet", index=False)

    # 2. SRG long-term rain gauge dataset (1975-2026, 42 years present)
    srg = pd.read_parquet(RAW_DIR / "srg_rain.parquet").copy()
    srg["date"] = pd.to_datetime(srg["date"].astype(str).str.rstrip("Z"), format="%Y-%m-%d")
    srg["station_id"] = srg["srgid"].astype(str).str.strip()
    srg["rainfall_24h_mm"] = srg["rainfall"].astype(float)
    srg_raw_dups = int(srg.duplicated(subset=["date", "station_id"]).sum())
    # Deduplicate the 7 duplicate (station_id, date) pairs on 2021-08-12 by keeping
    # the later measurement hour (time_of_measurement 6.0 vs 5.0).
    srg_sorted = srg.sort_values(["station_id", "date", "time_of_measurement"], na_position="first")
    srg_dedup = srg_sorted.drop_duplicates(subset=["station_id", "date"], keep="last").copy()
    srg_clean = srg_dedup[["date", "station_id", "rainfall_24h_mm", "time_of_measurement"]].copy()
    srg_clean["source"] = "srg_rain"
    # Flag negative/impossible values (none found in Stage 1)
    srg_neg = int((srg_clean["rainfall_24h_mm"] < 0).sum())
    srg_clean.loc[srg_clean["rainfall_24h_mm"] < 0, "rainfall_24h_mm"] = np.nan
    srg_clean.to_parquet(PROCESSED_DIR / "rainfall_srg_clean.parquet", index=False)

    # 3. NASA POWER daily reanalysis grid point (Nov 2020 - Dec 2023)
    pwr_path = RAW_DIR / "POWER_Point_Daily_20201101_20231231_013d08N_080d27E_UTC.csv"
    skip = 0
    with open(pwr_path, "r", encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            if line.strip() == "-END HEADER-":
                skip = i + 1
                break
    pwr = pd.read_csv(pwr_path, skiprows=skip)
    pwr["date"] = pd.to_datetime(pwr["YEAR"].astype(str) + "-" + pwr["DOY"].astype(str), format="%Y-%j")
    pwr["rainfall_24h_mm"] = pwr["PRECTOTCORR"].astype(float).replace(-999.0, np.nan)
    pwr_clean = pwr[["date", "rainfall_24h_mm"]].copy()
    pwr_clean["station_id"] = "POWER_MERRA2_13.08N_80.27E"
    pwr_clean["source"] = "nasa_power_merra2"
    pwr_clean.to_parquet(PROCESSED_DIR / "rainfall_power_clean.parquet", index=False)

    return {
        "gcc_rows_total": int(len(gcc_clean)),
        "gcc_rows_valid_24h": int(gcc_clean["rainfall_24h_mm"].notna().sum()),
        "gcc_null_24h_pct": round(100.0 * gcc_clean["rainfall_24h_mm"].isna().mean(), 2),
        "gcc_duplicates_dropped": gcc_dups,
        "gcc_active_date_range": [
            str(gcc_clean.loc[gcc_clean["rainfall_24h_mm"].notna(), "date"].min().date()),
            str(gcc_clean.loc[gcc_clean["rainfall_24h_mm"].notna(), "date"].max().date()),
        ],
        "srg_rows_raw": int(len(srg)),
        "srg_rows_after_dedup": int(len(srg_clean)),
        "srg_duplicate_station_days_resolved": srg_raw_dups,
        "srg_negative_replaced_with_nan": srg_neg,
        "srg_date_range": [str(srg_clean["date"].min().date()), str(srg_clean["date"].max().date())],
        "power_rows_total": int(len(pwr_clean)),
        "power_rows_valid_24h": int(pwr_clean["rainfall_24h_mm"].notna().sum()),
        "power_date_range": [str(pwr_clean["date"].min().date()), str(pwr_clean["date"].max().date())],
    }


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    _, _, hotspots_audit = clean_hotspots_2015()
    ref_audit = clean_reference_layers()
    rain_audit = clean_rainfall_datasets()

    audit = {
        "hotspots_2015": hotspots_audit,
        "reference_layers": ref_audit,
        "rainfall_datasets": rain_audit,
        "excluded_raw_datasets": {
            "hotspots_vellore_2015.parquet": "Outside Chennai metro area (Vellore/Nemili/Arakkonam).",
            "reports_scrubbed.parquet": "161/170 Chennai rows are level=1 ('No water stagnation'), 165/170 in Nov 2025 alone, only 1 severe (level=6) report; 3 Bengaluru test points. Unusable as supervised flood target.",
            "rainfall_statewise_daily_imd.csv": "State-level Tamil Nadu aggregate for Aug-Dec 2026 only; too coarse and no temporal overlap.",
            "tn_rain_stations.csv/.parquet": "Identical single-day snapshot (2023-12-25), only 11 Chennai stations. Not a time series.",
        },
    }

    with open(REPORTS_DIR / "preprocessing_audit.json", "w", encoding="utf-8") as fh:
        json.dump(audit, fh, indent=2)

    print("Preprocessing complete.")
    print(f"  Harmonized 2015 hotspots: {hotspots_audit['harmonized_total_rows']} rows")
    print(f"  Excluded Tiruvallur rows: {hotspots_audit['excluded_tiruvallur_count']}")
    print(f"  Collapsed centroid rows:  {hotspots_audit['rows_in_collapsed_centroids']} "
          f"({hotspots_audit['rows_with_conflicting_3class_at_same_coord']} with conflicting 3-class labels)")
    print(f"  3-class counts:           {hotspots_audit['class_distribution_3class']}")
    print(f"  Audit saved to:           {REPORTS_DIR / 'preprocessing_audit.json'}")


if __name__ == "__main__":
    main()
