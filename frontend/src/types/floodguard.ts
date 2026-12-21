export type RiskLevel = 'Low' | 'Medium' | 'High';
export type SusceptibilityLevel = 'Low' | 'High';

export interface PredictRequest {
  latitude: number;
  longitude: number;
  rainfall_24h_mm: number;
}

export interface PredictResponse {
  location: {
    latitude: number;
    longitude: number;
  };
  susceptibility: {
    predicted_class: SusceptibilityLevel;
    relative_score_high: number;
    model_name: string;
    feature_set: string;
    feature_count: number;
    is_calibrated_probability: boolean;
    note: string;
  };
  rainfall: {
    rainfall_24h_mm: number;
    rainfall_severity: RiskLevel;
    imd_sub_category: string;
    rule_basis: string;
    extreme_advisory: string | null;
    is_ml_prediction: boolean;
  };
  overall_risk: {
    overall_risk: RiskLevel;
    method: string;
    disclaimer: string;
  };
  contributing_factors: string[];
  computed_features: Record<string, number | null>;
  feature_source: string;
  data_quality_notes: string[];
  limitations: string[];
}

export interface HealthResponse {
  status: 'ok' | 'degraded';
  model_loaded: boolean;
  rainfall_config_loaded: boolean;
  reference_layers_loaded: boolean;
  model_name?: string | null;
  feature_set?: string | null;
  feature_count?: number | null;
  error?: string | null;
}

export interface Hotspot2015 {
  id: string;
  name: string;
  adminArea: string;
  subArea: string;
  source: string;
  lat: number;
  lon: number;
  vuln3: 'Low' | 'Medium' | 'High';
  vuln4: 'Low' | 'Medium' | 'High' | 'Very High';
  isGcc: boolean;
  clean: boolean;
  inFlood2005: boolean;
  distFlood2005M: number;
}

export interface Hotspot2005 {
  id: string;
  name: string;
  depth: number;
  lat: number;
  lon: number;
}

export interface Hotspot2020 {
  id: string;
  name: string;
  lat: number;
  lon: number;
}

export interface AnalyticsSummary {
  kpis: {
    harmonizedHotspots2015: number;
    cleanBinaryTrainingRows: number;
    floodPolygons2005: number;
    surveyedHotspots2005: number;
    nem2020ValidationPoints: number;
    srgObservations: number;
    gccValid24hObs: number;
    spatialBlocks3km: number;
  };
  annualRainfallTrends: Array<{
    year: number;
    missing: boolean;
    max24hMm: number | null;
    heavyDaysPerStation: number | null;
    p95RainyMm: number | null;
    stations: number;
  }>;
  monthlyRainfallProfile: Array<{
    month: string;
    rainyDayPct: number;
    heavyDayPct: number;
    srgMaxMm: number;
    powerAvgDailyMm: number;
  }>;
  gccPeakEvents: Array<{
    date: string;
    station: string;
    zoneNo: number;
    rainfall24hMm: number;
  }>;
  severityBySource: Array<{
    source: string;
    Low: number;
    Medium: number;
    High: number;
    total: number;
  }>;
  severity4Class: Array<{ tier: string; count: number }>;
  adminAreaDistribution: Array<{
    area: string;
    Low: number;
    Medium: number;
    High: number;
    total: number;
  }>;
  rainfallSources: Array<{
    source: string;
    nObs: number;
    zeroRainPct: number;
    rainyP50: number;
    rainyP75: number;
    rainyP95: number;
    maxMm: number;
    tierCounts: { Low: number; Medium: number; High: number };
    tierPctRainy: { Low: number; Medium: number; High: number };
  }>;
  rainfallThresholds: {
    lowMaxMm: number;
    mediumMaxMm: number;
    highMinMm: number;
    veryHeavyMinMm: number;
    extremeMinMm: number;
  };
  modelMetadata: {
    name: string;
    featureSet: string;
    featureCount: number;
    trainingRows: number;
    classCounts: { Low: number; High: number };
    confusionMatrix: number[][];
    validationStrategy: string;
    accuracy: number;
    precision: number;
    recall: number;
    f1: number;
    prAuc: number;
    rocAuc: number;
    nem2020Check: {
      n_nem2020_hotspots: number;
      predicted_high_count: number;
      predicted_low_count: number;
      predicted_high_pct: number;
      median_score_high: number;
      mean_score_high: number;
    };
  };
  modelComparison: {
    primaryOriginalSetA: ModelMetricRow[];
    primaryRefinedV2: ModelMetricRow[];
    gccControlRefinedV2: ModelMetricRow[];
  };
  foldMetrics: Array<{
    fold: string;
    testRows: number;
    accuracy: number;
    precision: number;
    recall: number;
    f1: number;
    prAuc: number;
    rocAuc: number;
  }>;
  featureImportance: Array<{
    feature: string;
    key: string;
    importance: number;
  }>;
  unavailableFeatures: string[];
}

export interface ModelMetricRow {
  model: string;
  featureSet: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1: number;
  prAuc: number;
  rocAuc: number;
}
