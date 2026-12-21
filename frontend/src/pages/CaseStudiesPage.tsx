import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Calendar, CloudRain, Crosshair, ExternalLink, Info, MapPin } from 'lucide-react';
import { CASE_STUDIES } from '../data/caseStudies';
import { useFloodGuard } from '../context/FloodGuardContext';

export const CaseStudiesPage: React.FC = () => {
  const [filter, setFilter] = useState<'All' | 'Major Event' | 'Neighborhood Hotspot'>('All');
  const { setSelected, runPrediction } = useFloodGuard();
  const navigate = useNavigate();

  const items = filter === 'All' ? CASE_STUDIES : CASE_STUDIES.filter((c) => c.category === filter);

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <h1 className="font-display font-bold text-2xl text-[#102A43]">Historical Flood Case Studies</h1>
          <p className="text-sm text-[#486581] max-w-2xl">
            Documented flooding incidents across Chennai sourced from IMD, GCC, SRG rain gauges, OpenCity, and reputable
            news reports. These records are strictly <strong>historical observations</strong>—distinct from current model predictions.
          </p>
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          {(['All', 'Major Event', 'Neighborhood Hotspot'] as const).map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setFilter(cat)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold border transition-colors cursor-pointer ${
                filter === cat
                  ? 'bg-[#102A43] text-white border-[#102A43]'
                  : 'bg-white text-[#486581] border-[#DCE5EE] hover:border-[#176B87]'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Transparency banner */}
      <div className="rounded-xl border border-[#B2D8E5] bg-[#E6F4F8] px-4 py-3 text-xs text-[#102A43] flex items-start gap-2.5">
        <Info className="w-4 h-4 text-[#176B87] shrink-0 mt-0.5" aria-hidden="true" />
        <p>
          Rainfall figures cite only verified IMD, GCC, SRG, and news reports. Incident imagery uses bundled illustrative
          documentary visuals alongside direct links to verified Wikimedia Commons and government source archives.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {items.map((cs) => (
          <article key={cs.id} className="subtle-card overflow-hidden flex flex-col">
            <div className="relative h-52 bg-[#102A43]">
              <img src={cs.image} alt={cs.name} loading="lazy" className="w-full h-full object-cover" />
              <div
                className="absolute inset-0"
                style={{ background: 'linear-gradient(to top, rgba(16,42,67,0.75) 0%, transparent 55%)' }}
              />
              <span className="absolute top-3 left-3 rounded-md bg-[#102A43]/90 text-white text-[11px] font-semibold px-2.5 py-1">
                {cs.category}
              </span>
              <div className="absolute bottom-3 left-4 right-4 text-white">
                <h2 className="font-display font-bold text-xl leading-tight">{cs.name}</h2>
                <div className="mt-1 flex items-center gap-1.5 text-xs text-[#D9E2EC]">
                  <MapPin className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                  <span>{cs.location}</span>
                </div>
              </div>
            </div>

            <div className="p-5 flex-1 flex flex-col space-y-3 text-xs text-[#334E68]">
              <div className="flex items-center gap-1.5 font-semibold text-[#176B87]">
                <Calendar className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                <span>{cs.dateLabel}</span>
              </div>

              <div className="rounded-lg bg-[#F4F7FA] border border-[#E2E8F0] p-3 flex items-start gap-2">
                <CloudRain className="w-4 h-4 text-[#168AAD] shrink-0 mt-0.5" aria-hidden="true" />
                <div>
                  <div className="font-bold text-[#102A43] text-[11px] uppercase tracking-wider">Reported Rainfall</div>
                  <p className="mt-0.5 text-[#334E68]">{cs.reportedRainfall}</p>
                </div>
              </div>

              <div>
                <h3 className="font-bold text-[#102A43] mb-0.5">Primary Cause</h3>
                <p className="leading-relaxed">{cs.cause}</p>
              </div>

              <div className="flex-1">
                <h3 className="font-bold text-[#102A43] mb-0.5">Impact Summary</h3>
                <p className="leading-relaxed">{cs.impactSummary}</p>
              </div>

              <div className="pt-3 border-t border-[#E2E8F0] flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-3 text-[11px]">
                  <a
                    href={cs.sourceUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-[#176B87] hover:underline font-semibold"
                  >
                    <span>{cs.sourceLabel}</span>
                    <ExternalLink className="w-3 h-3" aria-hidden="true" />
                  </a>
                  {cs.secondarySourceUrl && cs.secondarySourceLabel && (
                    <a
                      href={cs.secondarySourceUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-[#486581] hover:underline"
                    >
                      <span>{cs.secondarySourceLabel}</span>
                      <ExternalLink className="w-3 h-3" aria-hidden="true" />
                    </a>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-2 pt-1">
                <button
                  type="button"
                  onClick={() => {
                    setSelected({ latitude: cs.lat, longitude: cs.lon, label: cs.name, rainfallMm: cs.suggestedRainfallMm });
                    navigate('/map');
                  }}
                  className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg bg-[#102A43] hover:bg-[#176B87] text-white font-semibold py-2 text-xs transition-colors cursor-pointer"
                >
                  <MapPin className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>View on Map</span>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setSelected({ latitude: cs.lat, longitude: cs.lon, label: cs.name, rainfallMm: cs.suggestedRainfallMm });
                    void runPrediction({ latitude: cs.lat, longitude: cs.lon, label: cs.name, rainfallMm: cs.suggestedRainfallMm });
                    navigate('/assess');
                  }}
                  className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg bg-[#F4F7FA] hover:bg-[#E6F4F8] text-[#102A43] border border-[#DCE5EE] font-semibold py-2 text-xs transition-colors cursor-pointer"
                >
                  <Crosshair className="w-3.5 h-3.5 text-[#176B87]" aria-hidden="true" />
                  <span>Assess Location</span>
                </button>
              </div>
              <p className="text-[10px] text-[#829AB1] italic">{cs.imageCaption}</p>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
};
