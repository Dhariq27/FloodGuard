import React, { useMemo } from 'react';
import { AlertCircle, CloudRain, History, Loader2, MapPin } from 'lucide-react';
import { ChennaiMap } from '../components/ChennaiMap';
import { PredictionResultPanel } from '../components/PredictionResultPanel';
import { RiskBadge } from '../components/RiskBadge';
import { useFloodGuard } from '../context/FloodGuardContext';
import { CHENNAI_PRESETS } from '../data/presetLocations';

const RAIN_PRESETS = [
  { label: 'Light (10 mm)', mm: 10 },
  { label: 'Moderate (45 mm)', mm: 45 },
  { label: 'Heavy (75 mm)', mm: 75 },
  { label: 'Very Heavy (140 mm)', mm: 140 },
  { label: 'Extreme (250 mm)', mm: 250 },
];

function haversineM(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const R = 6371000;
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos((lat1 * Math.PI) / 180) * Math.cos((lat2 * Math.PI) / 180) * Math.sin(dLon / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

export const AssessmentPage: React.FC = () => {
  const { selected, setSelected, prediction, predictLoading, predictError, runPrediction, hotspots2015 } =
    useFloodGuard();

  const nearbyHotspots = useMemo(() => {
    if (!hotspots2015.length) return [];
    return hotspots2015
      .map((h) => ({ ...h, distM: haversineM(selected.latitude, selected.longitude, h.lat, h.lon) }))
      .filter((h) => h.distM <= 2000)
      .sort((a, b) => a.distM - b.distM)
      .slice(0, 6);
  }, [hotspots2015, selected.latitude, selected.longitude]);

  const handleAssess = (e: React.FormEvent) => {
    e.preventDefault();
    void runPrediction();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display font-bold text-2xl text-[#102A43]">Location Risk Assessment</h1>
        <p className="text-sm text-[#486581]">
          Click anywhere inside Greater Chennai Metro, enter 24-hour rainfall, and review the full ML susceptibility,
          rainfall rule layer, 7 derived spatial features, and nearby 2015 records.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* Left: Input Form + Mini Map */}
        <div className="lg:col-span-5 space-y-4">
          <ChennaiMap
            heightClass="h-[340px]"
            onSelectPoint={(lat, lon, label) => setSelected({ latitude: lat, longitude: lon, label })}
          />

          <form onSubmit={handleAssess} className="subtle-card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-display font-bold text-sm text-[#102A43] flex items-center gap-2">
                <MapPin className="w-4 h-4 text-[#176B87]" aria-hidden="true" />
                Assessment Parameters
              </h2>
              <span className="text-[11px] font-medium text-[#627D98]">{selected.label}</span>
            </div>

            <div>
              <label htmlFor="preset-select" className="block text-xs font-semibold text-[#334E68] mb-1">
                Quick Preset Location
              </label>
              <select
                id="preset-select"
                value={CHENNAI_PRESETS.some((p) => p.name === selected.label) ? selected.label : ''}
                onChange={(e) => {
                  const found = CHENNAI_PRESETS.find((p) => p.name === e.target.value);
                  if (found) setSelected({ latitude: found.lat, longitude: found.lon, label: found.name });
                }}
                className="w-full rounded-lg border border-[#BCCCDC] bg-[#F8FAFC] px-3 py-2 text-xs focus:border-[#176B87]"
              >
                <option value="">Choose a Chennai neighborhood…</option>
                {CHENNAI_PRESETS.map((p) => (
                  <option key={p.name} value={p.name}>
                    {p.name} — {p.area}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label htmlFor="assess-lat" className="block text-xs font-semibold text-[#334E68] mb-1">
                  Latitude (°N)
                </label>
                <input
                  id="assess-lat"
                  type="number"
                  step="0.0001"
                  required
                  value={selected.latitude}
                  onChange={(e) => setSelected({ latitude: parseFloat(e.target.value), label: 'Custom Coordinates' })}
                  className="w-full rounded-lg border border-[#BCCCDC] px-3 py-2 text-xs tabular-nums focus:border-[#176B87]"
                />
              </div>
              <div>
                <label htmlFor="assess-lon" className="block text-xs font-semibold text-[#334E68] mb-1">
                  Longitude (°E)
                </label>
                <input
                  id="assess-lon"
                  type="number"
                  step="0.0001"
                  required
                  value={selected.longitude}
                  onChange={(e) => setSelected({ longitude: parseFloat(e.target.value), label: 'Custom Coordinates' })}
                  className="w-full rounded-lg border border-[#BCCCDC] px-3 py-2 text-xs tabular-nums focus:border-[#176B87]"
                />
              </div>
            </div>

            <div>
              <label htmlFor="assess-rain" className="block text-xs font-semibold text-[#334E68] mb-1 inline-flex items-center gap-1">
                <CloudRain className="w-3.5 h-3.5 text-[#168AAD]" aria-hidden="true" />
                24-Hour Rainfall (mm)
              </label>
              <input
                id="assess-rain"
                type="number"
                step="0.5"
                min={0}
                required
                value={selected.rainfallMm}
                onChange={(e) => setSelected({ rainfallMm: parseFloat(e.target.value) })}
                className="w-full rounded-lg border border-[#BCCCDC] px-3 py-2 text-xs tabular-nums focus:border-[#176B87]"
              />
              <div className="flex flex-wrap gap-1.5 mt-2">
                {RAIN_PRESETS.map((rp) => (
                  <button
                    key={rp.mm}
                    type="button"
                    onClick={() => setSelected({ rainfallMm: rp.mm })}
                    className={`rounded-md px-2 py-1 text-[11px] font-medium border transition-colors ${
                      selected.rainfallMm === rp.mm
                        ? 'bg-[#168AAD] text-white border-[#168AAD]'
                        : 'bg-[#F4F7FA] text-[#334E68] border-[#DCE5EE] hover:border-[#168AAD]'
                    }`}
                  >
                    {rp.label}
                  </button>
                ))}
              </div>
            </div>

            <button
              type="submit"
              disabled={predictLoading}
              className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-[#176B87] hover:bg-[#12566D] disabled:opacity-60 text-white font-semibold py-2.5 text-sm shadow-sm transition-colors cursor-pointer"
            >
              {predictLoading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
                  <span>Calling FastAPI /predict…</span>
                </>
              ) : (
                <span>Run Location Assessment</span>
              )}
            </button>

            {predictError && (
              <div role="alert" className="rounded-lg border border-[#EF9A9A] bg-[#FFEBEE] p-3 text-xs text-[#C62828] flex items-start gap-2">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
                <span>{predictError}</span>
              </div>
            )}
          </form>
        </div>

        {/* Right: Detailed Result Breakdown + Nearby Historical Hotspots */}
        <div className="lg:col-span-7 space-y-5">
          {prediction ? (
            <PredictionResultPanel prediction={prediction} />
          ) : (
            <div className="subtle-card p-10 text-center space-y-2">
              <MapPin className="w-8 h-8 text-[#176B87] mx-auto opacity-80" aria-hidden="true" />
              <h3 className="font-display font-bold text-base text-[#102A43]">Ready to Assess</h3>
              <p className="text-sm text-[#486581] max-w-md mx-auto">
                Click <strong>Run Location Assessment</strong> to request a live prediction from the Random Forest V2
                backend (`POST /predict`) for <strong>{selected.label}</strong>.
              </p>
            </div>
          )}

          {/* Nearby Historical Records (strictly informational, separate from model output!) */}
          <div className="subtle-card p-5">
            <div className="flex items-center justify-between gap-2 mb-3">
              <div className="flex items-center gap-2">
                <History className="w-4 h-4 text-[#176B87]" aria-hidden="true" />
                <h3 className="font-display font-bold text-sm text-[#102A43]">
                  Nearby Historical 2015 Flood Hotspots (≤ 2 km)
                </h3>
              </div>
              <span className="text-[11px] text-[#627D98]">Historical context only</span>
            </div>

            {nearbyHotspots.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[#DCE5EE] text-[#486581]">
                      <th className="py-2 pr-3 font-semibold">Location</th>
                      <th className="py-2 pr-3 font-semibold">Area</th>
                      <th className="py-2 pr-3 font-semibold">Distance</th>
                      <th className="py-2 font-semibold">2015 Label</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EDF2F7]">
                    {nearbyHotspots.map((h) => (
                      <tr key={h.id}>
                        <td className="py-2 pr-3 font-medium text-[#102A43]">{h.name}</td>
                        <td className="py-2 pr-3 text-[#486581]">{h.adminArea}</td>
                        <td className="py-2 pr-3 tabular-nums text-[#486581]">{h.distM.toFixed(0)} m</td>
                        <td className="py-2">
                          <RiskBadge level={h.vuln3} label={h.vuln4} size="sm" />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-xs text-[#627D98]">
                No recorded 2015 hotspot points lie within 2 km of this coordinate. Absence of a hotspot record does
                not guarantee a location is safe from flooding.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
