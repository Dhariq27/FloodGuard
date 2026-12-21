import React from 'react';
import {
  AlertCircle,
  AlertTriangle,
  CloudRain,
  Info,
  Layers,
  ShieldAlert,
  TrendingUp,
} from 'lucide-react';
import { RiskBadge } from './RiskBadge';
import type { PredictResponse } from '../types/floodguard';

interface Props {
  prediction: PredictResponse;
  compact?: boolean;
}

const BAR_COLOR: Record<string, string> = {
  Low: 'bg-[#2E7D32]',
  High: 'bg-[#C62828]',
};

const FEATURE_LABELS: Record<string, string> = {
  latitude: 'Latitude (°N)',
  longitude: 'Longitude (°E)',
  in_flood_2005: 'Inside 2005 Flood Extent',
  dist_to_flood_2005_m: 'Dist. to 2005 Extent (m)',
  nearest_flood_2005_poly_area_km2: 'Nearest 2005 Patch (km²)',
  flood_2005_area_1000m_pct: '2005 Flooded Area in 1 km (%)',
  hotspot_2005_idw_depth_k3: '2005 IDW Local Depth (k=3)',
};

export const PredictionResultPanel: React.FC<Props> = ({ prediction, compact = false }) => {
  const { susceptibility, rainfall, overall_risk, contributing_factors, computed_features, data_quality_notes, limitations } =
    prediction;
  const scorePct = Math.round(susceptibility.relative_score_high * 1000) / 10;

  return (
    <div className="space-y-4">
      {/* Top 3 KPI cards: Susceptibility, Rainfall Severity, Combined Risk */}
      <div className={`grid grid-cols-1 ${compact ? 'sm:grid-cols-3' : 'md:grid-cols-3'} gap-3`}>
        {/* Susceptibility */}
        <div className="subtle-card p-4">
          <div className="flex items-center justify-between gap-2 mb-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-[#486581]">
              ML Susceptibility
            </span>
            <TrendingUp className="w-4 h-4 text-[#176B87]" aria-hidden="true" />
          </div>
          <RiskBadge
            level={susceptibility.predicted_class}
            label={susceptibility.predicted_class}
            size={compact ? 'md' : 'lg'}
          />
          <p className="mt-2 text-[11px] text-[#627D98] leading-snug">
            {susceptibility.model_name} · {susceptibility.feature_count} pre-event features
          </p>
        </div>

        {/* Rainfall Severity */}
        <div className="subtle-card p-4">
          <div className="flex items-center justify-between gap-2 mb-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-[#486581]">
              Rainfall Severity
            </span>
            <CloudRain className="w-4 h-4 text-[#168AAD]" aria-hidden="true" />
          </div>
          <RiskBadge
            level={rainfall.rainfall_severity}
            label={rainfall.rainfall_severity}
            size={compact ? 'md' : 'lg'}
          />
          <p className="mt-2 text-[11px] text-[#627D98] leading-snug">
            {rainfall.rainfall_24h_mm.toFixed(1)} mm/24h · {rainfall.imd_sub_category}
          </p>
        </div>

        {/* Combined Overall Risk */}
        <div className="subtle-card p-4 border-l-4 border-l-[#102A43]">
          <div className="flex items-center justify-between gap-2 mb-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-[#486581]">
              Combined Risk
            </span>
            <ShieldAlert className="w-4 h-4 text-[#102A43]" aria-hidden="true" />
          </div>
          <RiskBadge
            level={overall_risk.overall_risk}
            label={`${overall_risk.overall_risk} Risk`}
            size={compact ? 'md' : 'lg'}
          />
          <p className="mt-2 text-[11px] text-[#627D98] leading-snug">
            Heuristic rule matrix (non-probabilistic)
          </p>
        </div>
      </div>

      {/* Relative Model Score Bar */}
      <div className="subtle-card p-4">
        <div className="flex items-center justify-between gap-3 mb-2">
          <div>
            <h4 className="text-sm font-bold text-[#102A43]">Relative Model Severity Score</h4>
            <p className="text-[11px] text-[#627D98]">
              Uncalibrated index (0–1) among reported 2015 hotspots — <strong>not</strong> a probability of flooding.
            </p>
          </div>
          <span className="text-2xl font-display font-bold text-[#102A43] tabular-nums">
            {susceptibility.relative_score_high.toFixed(3)}
          </span>
        </div>
        <div className="w-full h-3 rounded-full bg-[#E6EEF5] overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-500 ${BAR_COLOR[susceptibility.predicted_class]}`}
            style={{ width: `${Math.min(100, Math.max(4, scorePct))}%` }}
          />
        </div>
        <div className="flex justify-between text-[10.5px] text-[#627D98] mt-1">
          <span>0.0 (Lower relative severity)</span>
          <span>Threshold 0.50</span>
          <span>1.0 (Higher relative severity)</span>
        </div>
      </div>

      {/* Extreme Rainfall Advisory */}
      {rainfall.extreme_advisory && (
        <div className="rounded-xl border border-[#EF9A9A] bg-[#FFEBEE] p-3.5 flex items-start gap-2.5 text-xs text-[#8E0000]">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-[#C62828]" aria-hidden="true" />
          <div>
            <div className="font-bold">Extreme Rainfall Advisory</div>
            <p className="mt-0.5">{rainfall.extreme_advisory}</p>
          </div>
        </div>
      )}

      {/* Data Quality Notes */}
      {data_quality_notes.length > 0 && (
        <div className="rounded-xl border border-[#F9A825] bg-[#FFF8E1] p-3.5 flex items-start gap-2.5 text-xs text-[#5C3D00]">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-[#B7791F]" aria-hidden="true" />
          <div>
            <div className="font-bold">Data Quality Warning</div>
            <ul className="mt-1 space-y-1 list-disc list-inside">
              {data_quality_notes.map((n, idx) => (
                <li key={idx}>{n}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* Contributing Factors */}
      <div className="subtle-card p-4">
        <div className="flex items-center gap-2 mb-2.5">
          <Info className="w-4 h-4 text-[#176B87]" aria-hidden="true" />
          <h4 className="text-sm font-bold text-[#102A43]">Contributing Factors &amp; Rule Basis</h4>
        </div>
        <ul className="space-y-1.5 text-xs text-[#334E68]">
          {contributing_factors.map((factor, idx) => (
            <li key={idx} className="flex items-start gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-[#168AAD] mt-1.5 shrink-0" aria-hidden="true" />
              <span>{factor}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* 7 Computed Features (full view) */}
      {!compact && (
        <div className="subtle-card p-4">
          <div className="flex items-center justify-between gap-2 mb-3">
            <div className="flex items-center gap-2">
              <Layers className="w-4 h-4 text-[#176B87]" aria-hidden="true" />
              <h4 className="text-sm font-bold text-[#102A43]">Backend-Derived Spatial Features (7)</h4>
            </div>
            <span className="text-[11px] font-medium text-[#486581] bg-[#EDF2F7] rounded px-2 py-0.5">
              2005 Pre-Event Reference
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5 text-xs">
            {Object.entries(computed_features).map(([k, v]) => (
              <div key={k} className="rounded-lg bg-[#F4F7FA] border border-[#E2E8F0] px-3 py-2">
                <div className="text-[11px] text-[#627D98]">{FEATURE_LABELS[k] ?? k}</div>
                <div className="font-semibold text-[#102A43] tabular-nums mt-0.5">
                  {v === null ? (
                    <span className="text-[#8C5B00]">null (median-imputed)</span>
                  ) : k === 'in_flood_2005' ? (
                    v === 1 ? 'Yes (1)' : 'No (0)'
                  ) : (
                    v
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Limitations disclaimer */}
      <div className="rounded-xl border border-[#DCE5EE] bg-[#F8FAFC] p-3.5 text-[11px] text-[#486581] space-y-1">
        <div className="font-bold text-[#102A43] uppercase tracking-wider text-[10.5px]">
          Model Limitations &amp; Prototype Notice
        </div>
        <ul className="space-y-0.5 list-disc list-inside">
          {limitations.slice(0, compact ? 2 : limitations.length).map((l, idx) => (
            <li key={idx}>{l}</li>
          ))}
        </ul>
      </div>
    </div>
  );
};
