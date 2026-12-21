import React, { useMemo, useState } from 'react';
import { AlertCircle, CloudRain, Loader2, MapPin, Search } from 'lucide-react';
import { ChennaiMap } from '../components/ChennaiMap';
import { PredictionResultPanel } from '../components/PredictionResultPanel';
import { useFloodGuard } from '../context/FloodGuardContext';
import { CHENNAI_PRESETS } from '../data/presetLocations';

export const DashboardPage: React.FC = () => {
  const { selected, setSelected, prediction, predictLoading, predictError, runPrediction } =
    useFloodGuard();
  const [searchQuery, setSearchQuery] = useState('');

  const filteredPresets = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return CHENNAI_PRESETS.slice(0, 6);
    return CHENNAI_PRESETS.filter(
      (p) => p.name.toLowerCase().includes(q) || p.area.toLowerCase().includes(q)
    );
  }, [searchQuery]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    void runPrediction();
  };

  return (
    <div className="space-y-5">
      {/* Compact Header Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="font-display font-bold text-2xl text-[#102A43]">Flood Risk Dashboard</h1>
          <p className="text-sm text-[#486581]">
            Select a location on the map or search Chennai neighborhoods, set 24-hour rainfall, and query the live FastAPI model.
          </p>
        </div>
        <div className="text-xs text-[#486581] bg-white border border-[#DCE5EE] rounded-lg px-3 py-2 shrink-0">
          Domain: <strong>12.50°–13.70°N</strong>, <strong>79.50°–80.50°E</strong>
        </div>
      </div>

      {/* Main 3-column layout: Controls (left) | Central Map | Results (right/bottom) */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
        {/* Input Control Card */}
        <form onSubmit={handleSubmit} className="xl:col-span-3 subtle-card p-4 space-y-4">
          <div className="flex items-center gap-2 border-b border-[#E2E8F0] pb-2.5">
            <MapPin className="w-4 h-4 text-[#176B87]" aria-hidden="true" />
            <h2 className="font-display font-bold text-sm text-[#102A43]">Location &amp; Rainfall</h2>
          </div>

          {/* Search box */}
          <div>
            <label htmlFor="dash-search" className="block text-xs font-semibold text-[#334E68] mb-1">
              Search Chennai Area
            </label>
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-[#829AB1] absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
              <input
                id="dash-search"
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="e.g., Velachery, Saidapet..."
                className="w-full rounded-lg border border-[#BCCCDC] bg-[#F8FAFC] pl-8 pr-3 py-2 text-xs text-[#102A43] focus:bg-white focus:border-[#176B87]"
              />
            </div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {filteredPresets.map((p) => (
                <button
                  key={p.name}
                  type="button"
                  onClick={() =>
                    setSelected({ latitude: p.lat, longitude: p.lon, label: p.name })
                  }
                  className={`rounded-md px-2 py-1 text-[11px] font-medium border transition-colors ${
                    selected.label === p.name
                      ? 'bg-[#176B87] text-white border-[#176B87]'
                      : 'bg-[#F4F7FA] text-[#334E68] border-[#DCE5EE] hover:border-[#168AAD]'
                  }`}
                >
                  {p.name}
                </button>
              ))}
            </div>
          </div>

          {/* Lat / Lon inputs */}
          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label htmlFor="dash-lat" className="block text-xs font-semibold text-[#334E68] mb-1">
                Latitude (°N)
              </label>
              <input
                id="dash-lat"
                type="number"
                step="0.0001"
                min={12.5}
                max={13.7}
                required
                value={selected.latitude}
                onChange={(e) =>
                  setSelected({ latitude: parseFloat(e.target.value), label: 'Custom Coordinates' })
                }
                className="w-full rounded-lg border border-[#BCCCDC] px-2.5 py-2 text-xs tabular-nums focus:border-[#176B87]"
              />
            </div>
            <div>
              <label htmlFor="dash-lon" className="block text-xs font-semibold text-[#334E68] mb-1">
                Longitude (°E)
              </label>
              <input
                id="dash-lon"
                type="number"
                step="0.0001"
                min={79.5}
                max={80.5}
                required
                value={selected.longitude}
                onChange={(e) =>
                  setSelected({ longitude: parseFloat(e.target.value), label: 'Custom Coordinates' })
                }
                className="w-full rounded-lg border border-[#BCCCDC] px-2.5 py-2 text-xs tabular-nums focus:border-[#176B87]"
              />
            </div>
          </div>

          {/* Rainfall input */}
          <div>
            <div className="flex items-center justify-between mb-1">
              <label htmlFor="dash-rain" className="text-xs font-semibold text-[#334E68] inline-flex items-center gap-1">
                <CloudRain className="w-3.5 h-3.5 text-[#168AAD]" aria-hidden="true" />
                24h Rainfall (mm)
              </label>
              <span className="text-[11px] font-bold text-[#176B87] tabular-nums">
                {selected.rainfallMm.toFixed(1)} mm
              </span>
            </div>
            <input
              id="dash-rain"
              type="number"
              step="0.5"
              min={0}
              required
              value={selected.rainfallMm}
              onChange={(e) => setSelected({ rainfallMm: parseFloat(e.target.value) })}
              className="w-full rounded-lg border border-[#BCCCDC] px-2.5 py-2 text-xs tabular-nums focus:border-[#176B87]"
            />
            <input
              type="range"
              aria-label="24-hour rainfall slider"
              min={0}
              max={300}
              step={1}
              value={Math.min(300, Math.max(0, Number.isNaN(selected.rainfallMm) ? 0 : selected.rainfallMm))}
              onChange={(e) => setSelected({ rainfallMm: parseFloat(e.target.value) })}
              className="w-full mt-2 accent-[#176B87]"
            />
            <div className="flex justify-between text-[10px] text-[#627D98] mt-0.5">
              <span>0 (Dry)</span>
              <span>25 (Med)</span>
              <span>64.5 (Heavy)</span>
              <span>300+</span>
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
                <span>Assessing Risk…</span>
              </>
            ) : (
              <span>Predict Risk</span>
            )}
          </button>

          {predictError && (
            <div role="alert" className="rounded-lg border border-[#EF9A9A] bg-[#FFEBEE] p-3 text-xs text-[#C62828] flex items-start gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
              <span>{predictError}</span>
            </div>
          )}
        </form>

        {/* Central Map Element */}
        <div className="xl:col-span-9 space-y-4">
          <ChennaiMap
            heightClass="h-[460px] lg:h-[520px]"
            onSelectPoint={(lat, lon, label) => {
              setSelected({ latitude: lat, longitude: lon, label });
            }}
          />

          {/* Result Panel */}
          {prediction ? (
            <PredictionResultPanel prediction={prediction} compact />
          ) : (
            <div className="subtle-card p-6 text-center text-sm text-[#486581]">
              Selected: <strong className="text-[#102A43]">{selected.label}</strong> ({selected.latitude.toFixed(4)}°N,{' '}
              {selected.longitude.toFixed(4)}°E) · <strong>{selected.rainfallMm.toFixed(1)} mm/24h</strong>. Click{' '}
              <strong className="text-[#176B87]">Predict Risk</strong> to query the FastAPI Random Forest V2 backend.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
