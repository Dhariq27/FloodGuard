import React, { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Crosshair, Filter, MapPin, Search } from 'lucide-react';
import { ChennaiMap } from '../components/ChennaiMap';
import { RiskBadge } from '../components/RiskBadge';
import { useFloodGuard } from '../context/FloodGuardContext';

export const MapPage: React.FC = () => {
  const { hotspots2015, selected, setSelected, runPrediction } = useFloodGuard();
  const navigate = useNavigate();

  const [query, setQuery] = useState('');
  const [tierFilter, setTierFilter] = useState<'ALL' | 'Low' | 'Medium' | 'High'>('ALL');

  const matchingHotspots = useMemo(() => {
    const q = query.trim().toLowerCase();
    return hotspots2015
      .filter((h) => (tierFilter === 'ALL' ? true : h.vuln3 === tierFilter))
      .filter(
        (h) =>
          !q ||
          h.name.toLowerCase().includes(q) ||
          h.adminArea.toLowerCase().includes(q) ||
          h.subArea.toLowerCase().includes(q)
      )
      .slice(0, 40);
  }, [hotspots2015, query, tierFilter]);

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="font-display font-bold text-2xl text-[#102A43]">Interactive Flood Map</h1>
          <p className="text-sm text-[#486581]">
            Explore 658 verified 2015 hotspots, 235 pre-event 2005 flood polygons, 200 depth points, and 53 NEM 2020 validation points.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            void runPrediction();
            navigate('/assess');
          }}
          className="inline-flex items-center gap-2 rounded-lg bg-[#176B87] hover:bg-[#12566D] text-white text-sm font-semibold px-4 py-2.5 shrink-0 transition-colors cursor-pointer"
        >
          <Crosshair className="w-4 h-4" aria-hidden="true" />
          <span>Assess Selected Point</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
        {/* Searchable Hotspot Explorer */}
        <div className="lg:col-span-4 xl:col-span-3 subtle-card p-3.5 space-y-3 lg:max-h-[680px] flex flex-col">
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-[#829AB1] absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search 658 hotspots..."
              className="w-full rounded-lg border border-[#BCCCDC] bg-[#F8FAFC] pl-8 pr-3 py-2 text-xs focus:bg-white focus:border-[#176B87]"
            />
          </div>

          <div className="flex items-center gap-1.5 flex-wrap">
            <Filter className="w-3.5 h-3.5 text-[#627D98]" aria-hidden="true" />
            {(['ALL', 'High', 'Medium', 'Low'] as const).map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => setTierFilter(t)}
                className={`rounded px-2 py-0.5 text-[11px] font-semibold border ${
                  tierFilter === t
                    ? 'bg-[#102A43] text-white border-[#102A43]'
                    : 'bg-[#F4F7FA] text-[#486581] border-[#DCE5EE]'
                }`}
              >
                {t}
              </button>
            ))}
          </div>

          <div className="overflow-y-auto divide-y divide-[#E2E8F0] pr-1 max-h-[340px] lg:max-h-none flex-1">
            {matchingHotspots.map((h) => (
              <button
                key={h.id}
                type="button"
                onClick={() => setSelected({ latitude: h.lat, longitude: h.lon, label: h.name })}
                className={`w-full text-left py-2.5 px-2 rounded-md transition-colors hover:bg-[#F4F7FA] ${
                  selected.latitude === h.lat && selected.longitude === h.lon ? 'bg-[#E6F4F8]' : ''
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="text-xs font-semibold text-[#102A43] leading-snug">{h.name}</div>
                  <RiskBadge level={h.vuln3} label={h.vuln3} size="sm" />
                </div>
                <div className="text-[11px] text-[#627D98] mt-0.5 flex items-center gap-1">
                  <MapPin className="w-3 h-3 shrink-0" aria-hidden="true" />
                  <span className="truncate">{h.adminArea}</span>
                </div>
              </button>
            ))}
            {matchingHotspots.length === 0 && (
              <div className="py-8 text-center text-xs text-[#627D98]">No hotspots match your search.</div>
            )}
          </div>
          <div className="text-[10.5px] text-[#627D98] pt-1 border-t border-[#E2E8F0]">
            Showing {matchingHotspots.length} of {hotspots2015.length} historical hotspots (click to focus on map).
          </div>
        </div>

        {/* Full Interactive Map */}
        <div className="lg:col-span-8 xl:col-span-9">
          <ChennaiMap
            heightClass="h-[540px] lg:h-[680px]"
            defaultLayers={{ extent2005: true, hotspots2015: true, depths2005: true, nem2020: false }}
            onSelectPoint={(lat, lon, label) => setSelected({ latitude: lat, longitude: lon, label })}
          />
        </div>
      </div>
    </div>
  );
};
