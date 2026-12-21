import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle, Loader2 } from 'lucide-react';
import { useFloodGuard } from '../context/FloodGuardContext';

const COLORS = {
  navy: '#102A43',
  ocean: '#176B87',
  teal: '#168AAD',
  low: '#2E7D32',
  medium: '#F9A825',
  high: '#C62828',
  muted: '#829AB1',
};

export const AnalyticsPage: React.FC = () => {
  const { analytics, dataLoaded } = useFloodGuard();

  if (!dataLoaded || !analytics) {
    return (
      <div className="subtle-card p-12 flex items-center justify-center gap-3 text-sm text-[#486581]">
        <Loader2 className="w-5 h-5 animate-spin text-[#176B87]" aria-hidden="true" />
        <span>Loading verified datasets &amp; model metrics…</span>
      </div>
    );
  }

  const mm = analytics.modelMetadata;
  const cm = mm.confusionMatrix;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display font-bold text-2xl text-[#102A43]">Analytics &amp; Model Evaluation</h1>
        <p className="text-sm text-[#486581]">
          Every chart below is generated strictly from verified workspace datasets and out-of-fold spatial validation outputs.
          Historical observations and ML model results are clearly separated.
        </p>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'SRG Rainfall Obs.', value: analytics.kpis.srgObservations.toLocaleString(), sub: '1975–2026 (missing 2020 & 2022)' },
          { label: 'GCC Valid 24h Obs.', value: analytics.kpis.gccValid24hObs.toLocaleString(), sub: '30 urban gauges (Aug 2021–Dec 2023)' },
          { label: '2015 Harmonized Hotspots', value: analytics.kpis.harmonizedHotspots2015.toString(), sub: `${analytics.kpis.cleanBinaryTrainingRows} binary train rows` },
          { label: 'Spatial CV Blocks (3 km)', value: analytics.kpis.spatialBlocks3km.toString(), sub: 'Location-aware GroupKFold' },
        ].map((k) => (
          <div key={k.label} className="subtle-card p-4">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#486581]">{k.label}</div>
            <div className="mt-1 font-display font-extrabold text-2xl text-[#102A43] tabular-nums">{k.value}</div>
            <div className="text-[11px] text-[#627D98] mt-0.5">{k.sub}</div>
          </div>
        ))}
      </div>

      {/* Section: Historical Rainfall */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <div className="subtle-card p-5">
          <div className="flex items-start justify-between gap-2 mb-4">
            <div>
              <span className="text-[10.5px] font-bold uppercase tracking-wider text-[#168AAD]">Historical Data · SRG Gauges</span>
              <h2 className="font-display font-bold text-base text-[#102A43]">Annual Peak 24h Rainfall (2005–2025)</h2>
              <p className="text-xs text-[#627D98]">Gaps at 2020 &amp; 2022 reflect missing years in source file (not zero rain).</p>
            </div>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={analytics.annualRainfallTrends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="year" tick={{ fontSize: 11, fill: '#486581' }} />
                <YAxis tick={{ fontSize: 11, fill: '#486581' }} unit=" mm" />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="max24hMm"
                  name="Max 24h Rain (mm)"
                  stroke={COLORS.ocean}
                  strokeWidth={2.5}
                  dot={{ r: 3.5, fill: COLORS.navy }}
                  connectNulls={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="subtle-card p-5">
          <div className="mb-4">
            <span className="text-[10.5px] font-bold uppercase tracking-wider text-[#168AAD]">Historical Data · Seasonality</span>
            <h2 className="font-display font-bold text-base text-[#102A43]">Monthly Rainy-Day Frequency (%)</h2>
            <p className="text-xs text-[#627D98]">Northeast Monsoon peak clearly dominates Oct–Dec across 42 SRG years.</p>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.monthlyRainfallProfile}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#486581' }} />
                <YAxis tick={{ fontSize: 11, fill: '#486581' }} unit="%" />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="rainyDayPct" name="Rainy Days (≥2.5 mm)" fill={COLORS.teal} radius={[4, 4, 0, 0]} />
                <Bar dataKey="heavyDayPct" name="Heavy Days (≥64.5 mm)" fill={COLORS.high} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Section: Severity & Hotspot Distributions */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <div className="subtle-card p-5">
          <div className="mb-4">
            <span className="text-[10.5px] font-bold uppercase tracking-wider text-[#176B87]">Historical Data · 2015 Hotspots</span>
            <h2 className="font-display font-bold text-base text-[#102A43]">Severity Distribution by Municipality Source</h2>
            <p className="text-xs text-[#627D98]">
              GCC Chennai recorded only 1 Medium row (0.3%), which is why FloodGuard uses binary Low vs High ML training.
            </p>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.severityBySource}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="source" tick={{ fontSize: 11, fill: '#486581' }} />
                <YAxis tick={{ fontSize: 11, fill: '#486581' }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="Low" stackId="a" fill={COLORS.low} />
                <Bar dataKey="Medium" stackId="a" fill={COLORS.medium} />
                <Bar dataKey="High" stackId="a" fill={COLORS.high} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="subtle-card p-5">
          <div className="mb-4">
            <span className="text-[10.5px] font-bold uppercase tracking-wider text-[#176B87]">Historical Data · Location-Wise</span>
            <h2 className="font-display font-bold text-base text-[#102A43]">Top 12 Zones / Talukas by Hotspot Count</h2>
            <p className="text-xs text-[#627D98]">Location-wise breakdown across GCC zones, Tiruvallur, and Kancheepuram.</p>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.adminAreaDistribution} layout="vertical" margin={{ left: 32 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" tick={{ fontSize: 11, fill: '#486581' }} />
                <YAxis type="category" dataKey="area" width={112} tick={{ fontSize: 10.5, fill: '#334E68' }} />
                <Tooltip />
                <Bar dataKey="Low" stackId="a" fill={COLORS.low} />
                <Bar dataKey="Medium" stackId="a" fill={COLORS.medium} />
                <Bar dataKey="High" stackId="a" fill={COLORS.high} radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Rainfall Source Percentile Comparison */}
      <div className="subtle-card p-5">
        <div className="mb-4">
          <span className="text-[10.5px] font-bold uppercase tracking-wider text-[#168AAD]">Rainfall Rule Layer Basis</span>
          <h2 className="font-display font-bold text-base text-[#102A43]">
            Rainy-Day (≥2.5 mm) Percentiles &amp; Extremes by Source
          </h2>
          <p className="text-xs text-[#627D98]">
            NASA POWER smooths out localized cloudburst peaks (141 mm max vs 639 mm gauge) — used for comparison only, not street thresholds.
          </p>
        </div>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={analytics.rainfallSources}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="source" tick={{ fontSize: 11, fill: '#486581' }} />
              <YAxis tick={{ fontSize: 11, fill: '#486581' }} unit=" mm" />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Bar dataKey="rainyP50" name="Rainy p50 (mm)" fill={COLORS.teal} />
              <Bar dataKey="rainyP75" name="Rainy p75 (mm)" fill={COLORS.ocean} />
              <Bar dataKey="rainyP95" name="Rainy p95 (mm)" fill={COLORS.navy} />
              <Bar dataKey="maxMm" name="Observed Max (mm)" fill={COLORS.high} radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Section: Model Evaluation Metrics */}
      <div className="border-t border-[#DCE5EE] pt-6 space-y-5">
        <div>
          <span className="text-[10.5px] font-bold uppercase tracking-wider text-[#102A43]">
            ML Model Results · Nested 5×3 Spatial GroupKFold
          </span>
          <h2 className="font-display font-bold text-xl text-[#102A43]">
            Deployed Model: {mm.name} ({mm.featureSet}, {mm.featureCount} features)
          </h2>
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
          {/* Model Comparison */}
          <div className="subtle-card p-5">
            <h3 className="font-display font-bold text-base text-[#102A43] mb-1">
              Refined V2 Model Comparison (Primary Binary, n=530)
            </h3>
            <p className="text-xs text-[#627D98] mb-4">
              Random Forest V2 outperformed both Logistic Regression and XGBoost on spatial CV Recall, F1, PR-AUC, and ROC-AUC.
            </p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.modelComparison.primaryRefinedV2}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="model" tick={{ fontSize: 11, fill: '#486581' }} />
                  <YAxis domain={[0, 0.85]} tick={{ fontSize: 11, fill: '#486581' }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="prAuc" name="PR-AUC" fill={COLORS.navy} />
                  <Bar dataKey="recall" name="Recall (High)" fill={COLORS.high} />
                  <Bar dataKey="f1" name="F1 (High)" fill={COLORS.ocean} />
                  <Bar dataKey="rocAuc" name="ROC-AUC" fill={COLORS.teal} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Feature Importance */}
          <div className="subtle-card p-5">
            <h3 className="font-display font-bold text-base text-[#102A43] mb-1">
              Feature Importance (Deployed Random Forest V2)
            </h3>
            <p className="text-xs text-[#627D98] mb-4">
              All 7 strictly pre-event features after removing redundant coordinates &amp; GCC-proxy columns.
            </p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.featureImportance} layout="vertical" margin={{ left: 24 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis type="number" tick={{ fontSize: 11, fill: '#486581' }} />
                  <YAxis type="category" dataKey="feature" width={165} tick={{ fontSize: 10.5, fill: '#334E68' }} />
                  <Tooltip />
                  <Bar dataKey="importance" name="Importance" radius={[0, 4, 4, 0]}>
                    {analytics.featureImportance.map((_entry, idx) => (
                      <Cell key={idx} fill={idx < 2 ? COLORS.navy : idx < 5 ? COLORS.ocean : COLORS.teal} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Fold Stability + Confusion Matrix + Unavailable Features */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-5 subtle-card p-5">
            <h3 className="font-display font-bold text-base text-[#102A43] mb-1">Spatial Fold Stability</h3>
            <p className="text-xs text-[#627D98] mb-3">
              Fold 5 dropped to PR-AUC 0.481, showing genuine geographic variation across Chennai.
            </p>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={analytics.foldMetrics}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="fold" tick={{ fontSize: 11, fill: '#486581' }} />
                  <YAxis domain={[0.2, 0.9]} tick={{ fontSize: 11, fill: '#486581' }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Line type="monotone" dataKey="prAuc" name="PR-AUC" stroke={COLORS.navy} strokeWidth={2.5} />
                  <Line type="monotone" dataKey="recall" name="Recall (High)" stroke={COLORS.high} strokeWidth={2.5} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="lg:col-span-4 subtle-card p-5 flex flex-col justify-between">
            <div>
              <h3 className="font-display font-bold text-base text-[#102A43] mb-1">Out-of-Fold Confusion Matrix</h3>
              <p className="text-xs text-[#627D98] mb-4">Primary binary (n={mm.trainingRows}): catches 171 / 260 High hotspots.</p>
              <div className="grid grid-cols-3 gap-2 text-center text-xs">
                <div />
                <div className="font-semibold text-[#486581]">Pred Low</div>
                <div className="font-semibold text-[#486581]">Pred High</div>

                <div className="font-semibold text-[#486581] flex items-center justify-end pr-2">True Low</div>
                <div className="rounded-lg bg-[#E8F5E9] border border-[#A5D6A7] py-4 font-display font-bold text-lg text-[#2E7D32]">
                  {cm[0][0]}
                </div>
                <div className="rounded-lg bg-[#FFF8E1] border border-[#F9A825] py-4 font-display font-bold text-lg text-[#8C5B00]">
                  {cm[0][1]}
                </div>

                <div className="font-semibold text-[#486581] flex items-center justify-end pr-2">True High</div>
                <div className="rounded-lg bg-[#FFEBEE] border border-[#EF9A9A] py-4 font-display font-bold text-lg text-[#C62828]">
                  {cm[1][0]}
                </div>
                <div className="rounded-lg bg-[#E8F5E9] border border-[#A5D6A7] py-4 font-display font-bold text-lg text-[#2E7D32]">
                  {cm[1][1]}
                </div>
              </div>
            </div>
            <div className="mt-4 text-[11px] text-[#486581] grid grid-cols-3 gap-2 text-center border-t border-[#E2E8F0] pt-3">
              <div><strong className="text-[#102A43]">{(mm.accuracy * 100).toFixed(1)}%</strong><br />Accuracy</div>
              <div><strong className="text-[#102A43]">{(mm.recall * 100).toFixed(1)}%</strong><br />Recall (High)</div>
              <div><strong className="text-[#102A43]">{mm.prAuc.toFixed(3)}</strong><br />PR-AUC</div>
            </div>
          </div>

          <div className="lg:col-span-3 subtle-card p-5 bg-[#FFFBF2] border-[#F9A825]/60">
            <div className="flex items-center gap-2 text-[#8C5B00] font-display font-bold text-sm mb-2">
              <AlertTriangle className="w-4 h-4 shrink-0" aria-hidden="true" />
              <span>Unavailable Data Layers</span>
            </div>
            <p className="text-xs text-[#5C3D00] mb-3">
              These critical flood drivers were <strong>not present</strong> in the uploaded datasets and were never fabricated:
            </p>
            <ul className="space-y-1.5 text-xs text-[#5C3D00] list-disc list-inside">
              {analytics.unavailableFeatures.map((f) => (
                <li key={f}>{f}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};
