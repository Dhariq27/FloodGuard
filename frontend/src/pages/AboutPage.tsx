import React from 'react';
import { AlertTriangle, Cpu, Database, Server, Shield } from 'lucide-react';
import { API_BASE_URL } from '../services/api';

export const AboutPage: React.FC = () => {
  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="font-display font-bold text-2xl text-[#102A43]">About FloodGuard</h1>
        <p className="text-sm text-[#486581] mt-1">
          A transparent urban flood susceptibility &amp; rainfall severity prototype built for Greater Chennai Metro.
        </p>
      </div>

      {/* Prototype warning */}
      <div className="rounded-xl border border-[#F9A825] bg-[#FFF8E1] p-4 flex items-start gap-3 text-xs text-[#5C3D00]">
        <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-[#B7791F]" aria-hidden="true" />
        <div className="space-y-1">
          <div className="font-bold text-sm">Important Prototype Disclaimer</div>
          <p className="leading-relaxed">
            FloodGuard is a <strong>historical susceptibility assessment prototype</strong>, NOT a validated real-time
            flood forecasting or emergency alert system. Scores represent relative historical severity (<code>Low</code> vs{' '}
            <code>High</code>) among reported 2015 flood hotspots—never calibrated real-world probabilities of flooding, and
            never a guarantee that unrecorded streets will remain dry.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <div className="subtle-card p-5 space-y-2.5">
          <div className="flex items-center gap-2 font-display font-bold text-base text-[#102A43]">
            <Cpu className="w-4 h-4 text-[#176B87]" aria-hidden="true" />
            <span>ML Pipeline &amp; Model Choice</span>
          </div>
          <p className="text-xs text-[#486581] leading-relaxed">
            After rigorous feature auditing and confounding removal, <strong>Random Forest V2</strong> (7 pre-event
            spatial features, <code>max_depth=8</code>, <code>min_samples_leaf=3</code>, balanced class weights) outperformed
            both Logistic Regression and XGBoost on nested 5×3 spatial <code>StratifiedGroupKFold</code> validation across
            both Greater Chennai (<code>Recall 0.658</code>, <code>F1 0.622</code>, <code>PR-AUC 0.600</code>) and the
            uniform single-agency GCC control (<code>ROC-AUC 0.687</code>, <code>PR-AUC 0.574</code>).
          </p>
        </div>

        <div className="subtle-card p-5 space-y-2.5">
          <div className="flex items-center gap-2 font-display font-bold text-base text-[#102A43]">
            <Server className="w-4 h-4 text-[#176B87]" aria-hidden="true" />
            <span>FastAPI Backend Integration</span>
          </div>
          <ul className="text-xs text-[#486581] space-y-1.5 list-disc list-inside">
            <li>Base URL: <code>{API_BASE_URL || '(not configured — set VITE_API_URL)'}</code></li>
            <li><code>GET /</code> — API metadata &amp; prototype notice</li>
            <li><code>GET /health</code> — Live model &amp; reference-layer readiness</li>
            <li><code>POST /predict</code> — Derives exact 7 spatial features server-side from lat/lon + applies separate rainfall rules</li>
          </ul>
        </div>

        <div className="subtle-card p-5 space-y-2.5">
          <div className="flex items-center gap-2 font-display font-bold text-base text-[#102A43]">
            <Database className="w-4 h-4 text-[#176B87]" aria-hidden="true" />
            <span>Primary Verified Datasets</span>
          </div>
          <ul className="text-xs text-[#486581] space-y-1 list-disc list-inside">
            <li>GCC, Kancheepuram &amp; Tiruvallur 2015 hotspots (658 harmonized; 530 clean binary)</li>
            <li>IRS 2005 flood extent polygons (235) &amp; surveyed depths (200)</li>
            <li>GCC NEM 2020 hotspots (53, presence-only future sanity check)</li>
            <li>SRG long-term rain gauges (662,897 obs, 1975–2026) &amp; GCC ARG panel (2021–2023)</li>
            <li>NASA POWER daily reanalysis (2020–2023, comparison only)</li>
          </ul>
        </div>

        <div className="subtle-card p-5 space-y-2.5">
          <div className="flex items-center gap-2 font-display font-bold text-base text-[#102A43]">
            <Shield className="w-4 h-4 text-[#176B87]" aria-hidden="true" />
            <span>Planned Future Upgrades</span>
          </div>
          <ul className="text-xs text-[#486581] space-y-1 list-disc list-inside">
            <li>Integrate SRTM DEM elevation, slope, and topographic wetness index</li>
            <li>Add OpenStreetMap waterways, lakes, and GCC stormwater drain network</li>
            <li>Incorporate multi-monsoon dated flood logs / SAR inundation maps</li>
            <li>Calibrate probabilities only after multi-event held-out validation</li>
          </ul>
        </div>
      </div>

      <div className="subtle-card p-5">
        <h2 className="font-display font-bold text-base text-[#102A43] mb-3">
          Overall Combined Risk Matrix (Non-ML Heuristic)
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full max-w-xl text-xs text-center border border-[#DCE5EE]">
            <thead className="bg-[#102A43] text-white">
              <tr>
                <th className="py-2 px-3 text-left">ML Susceptibility \ 24h Rain</th>
                <th className="py-2 px-3">Low (&lt;25 mm)</th>
                <th className="py-2 px-3">Medium (25–64.4 mm)</th>
                <th className="py-2 px-3">High (≥64.5 mm)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#DCE5EE]">
              <tr>
                <td className="py-2 px-3 text-left font-semibold bg-[#F4F7FA]">Low</td>
                <td className="bg-[#E8F5E9] text-[#2E7D32] font-semibold">Low</td>
                <td className="bg-[#E8F5E9] text-[#2E7D32] font-semibold">Low</td>
                <td className="bg-[#FFF8E1] text-[#8C5B00] font-semibold">Medium</td>
              </tr>
              <tr>
                <td className="py-2 px-3 text-left font-semibold bg-[#F4F7FA]">High</td>
                <td className="bg-[#FFF8E1] text-[#8C5B00] font-semibold">Medium</td>
                <td className="bg-[#FFEBEE] text-[#C62828] font-semibold">High</td>
                <td className="bg-[#FFEBEE] text-[#C62828] font-semibold">High</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
