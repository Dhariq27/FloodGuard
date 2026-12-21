import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  BarChart3,
  CloudRain,
  Crosshair,
  Database,
  Layers,
  MapPin,
  ShieldCheck,
} from 'lucide-react';
import { CASE_STUDIES } from '../data/caseStudies';
import { useFloodGuard } from '../context/FloodGuardContext';

export const HomePage: React.FC = () => {
  const { setSelected, runPrediction } = useFloodGuard();
  const navigate = useNavigate();

  const handleViewCaseOnMap = (lat: number, lon: number, name: string, rainMm: number) => {
    setSelected({ latitude: lat, longitude: lon, label: name, rainfallMm: rainMm });
    void runPrediction({ latitude: lat, longitude: lon, label: name, rainfallMm: rainMm });
    navigate('/map');
  };

  return (
    <div>
      {/* Hero Section with Aerial Chennai Flood Photo & Dark Navy Overlay */}
      <section className="relative overflow-hidden bg-[#102A43] text-white">
        <img
          src="/images/hero-chennai-flood.jpg"
          alt="Aerial view of monsoon flooding across Chennai arterial roads and neighborhoods"
          fetchPriority="high"
          width="1600"
          height="900"
          className="absolute inset-0 w-full h-full object-cover object-center opacity-55"
        />
        <div
          className="absolute inset-0"
          style={{
            background:
              'linear-gradient(105deg, rgba(10,28,46,0.92) 0%, rgba(16,42,67,0.82) 52%, rgba(23,107,135,0.58) 100%)',
          }}
        />

        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 sm:py-28 lg:py-32">
          <div className="max-w-3xl">
            <div className="inline-flex items-center gap-2 rounded-full bg-white/10 border border-white/20 px-3.5 py-1 text-xs font-semibold text-[#D9E2EC] mb-6">
              <span className="w-2 h-2 rounded-full bg-[#7FDBDA]" aria-hidden="true" />
              Greater Chennai Metro · Historical Susceptibility Prototype
            </div>

            <h1 className="font-display font-extrabold text-3xl sm:text-5xl lg:text-[54px] tracking-tight leading-[1.1] text-white">
              Intelligent Urban Flood Risk Assessment
            </h1>

            <p className="mt-5 text-base sm:text-lg text-[#D9E2EC] leading-relaxed max-w-2xl">
              FloodGuard combines verified 2005 &amp; 2015 Chennai flood records, a refined Random Forest spatial model,
              and IMD-aligned 24-hour rainfall severity rules into one transparent civic intelligence platform.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3.5">
              <Link
                to="/map"
                className="inline-flex items-center gap-2 rounded-lg bg-[#176B87] hover:bg-[#168AAD] text-white font-semibold px-6 py-3 text-sm shadow-md transition-colors"
              >
                <MapPin className="w-4 h-4" aria-hidden="true" />
                <span>Explore Risk Map</span>
              </Link>
              <Link
                to="/assess"
                className="inline-flex items-center gap-2 rounded-lg bg-white text-[#102A43] hover:bg-[#F4F7FA] font-semibold px-6 py-3 text-sm shadow-md transition-colors"
              >
                <Crosshair className="w-4 h-4 text-[#176B87]" aria-hidden="true" />
                <span>Assess Location</span>
              </Link>
              <Link
                to="/analytics"
                className="inline-flex items-center gap-2 rounded-lg border border-white/30 bg-white/5 hover:bg-white/15 text-white font-medium px-5 py-3 text-sm transition-colors"
              >
                <BarChart3 className="w-4 h-4" aria-hidden="true" />
                <span>View Analytics</span>
              </Link>
            </div>
          </div>

          <p className="mt-8 text-[11px] text-[#BCCCDC]/90 max-w-xl">
            Hero visual: illustrative aerial depiction of Chennai monsoon flooding. All statistics, map layers, and
            model metrics below come directly from verified workspace datasets.
          </p>
        </div>
      </section>

      {/* Verified Dataset KPI Strip */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 -mt-8 relative z-10">
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
          {[
            { label: '2015 Flood Hotspots', value: '658', sub: 'GCC, Kancheepuram & Tiruvallur' },
            { label: '2005 Flood Polygons', value: '235', sub: 'Pre-event IRS inundation layer' },
            { label: 'Historical Rain Obs.', value: '662,897', sub: 'SRG gauges (1975–2026, 42 yrs)' },
            { label: 'Spatial CV Recall (High)', value: '65.8%', sub: 'Random Forest V2 (7 features)' },
          ].map((stat) => (
            <div key={stat.label} className="subtle-card p-4 sm:p-5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-[#486581]">
                {stat.label}
              </div>
              <div className="mt-1 font-display font-extrabold text-2xl sm:text-3xl text-[#102A43] tabular-nums">
                {stat.value}
              </div>
              <div className="mt-0.5 text-xs text-[#627D98]">{stat.sub}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Hybrid Architecture Strip */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="max-w-2xl mb-10">
          <div className="text-xs font-bold uppercase tracking-wider text-[#176B87] mb-2">
            Transparent Hybrid Design
          </div>
          <h2 className="font-display font-bold text-2xl sm:text-3xl text-[#102A43]">
            Built for Scientific Honesty, Not Black-Box Claims
          </h2>
          <p className="mt-2 text-sm text-[#486581] leading-relaxed">
            FloodGuard keeps historical spatial susceptibility and 24-hour rainfall severity as two separate, inspectable
            components so decision-makers always understand what drives each risk assessment.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {[
            {
              icon: Layers,
              title: '1. Spatial Susceptibility (ML)',
              body: 'A refined Random Forest model trained on 530 clean 2015 hotspots using only 7 non-redundant pre-event 2005 spatial features. Evaluated with 5-fold 3 km spatial GroupKFold validation.',
            },
            {
              icon: CloudRain,
              title: '2. Rainfall Severity (Rules)',
              body: 'Non-ML rule layer classifying 24h rainfall into Low (<25 mm), Medium (25–64.4 mm), and High (≥64.5 mm) using 42-year SRG rainy-day percentiles and official IMD thresholds.',
            },
            {
              icon: ShieldCheck,
              title: '3. Verified Limitations',
              body: 'Explicitly marks scores as uncalibrated relative severity among known hotspots, flags missing 2005 depth coverage (>5 km), and lists unavailable terrain layers like DEM and drainage.',
            },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.title} className="subtle-card p-6">
                <div className="w-10 h-10 rounded-lg bg-[#E6F4F8] text-[#176B87] flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5" aria-hidden="true" />
                </div>
                <h3 className="font-display font-bold text-base text-[#102A43]">{item.title}</h3>
                <p className="mt-2 text-sm text-[#486581] leading-relaxed">{item.body}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Historical Case Studies Preview */}
      <section className="bg-white border-y border-[#DCE5EE] py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-10">
            <div>
              <div className="text-xs font-bold uppercase tracking-wider text-[#176B87] mb-2">
                Historical Evidence Base
              </div>
              <h2 className="font-display font-bold text-2xl sm:text-3xl text-[#102A43]">
                Chennai Flood Case Studies
              </h2>
              <p className="mt-1.5 text-sm text-[#486581]">
                Verified historical events from IMD, GCC, SRG gauges, and OpenCity — distinct from current model predictions.
              </p>
            </div>
            <Link
              to="/case-studies"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#176B87] hover:text-[#102A43] shrink-0"
            >
              <span>All 7 case studies</span>
              <ArrowRight className="w-4 h-4" aria-hidden="true" />
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {CASE_STUDIES.slice(0, 3).map((cs) => (
              <article key={cs.id} className="subtle-card overflow-hidden flex flex-col">
                <div className="relative h-48 bg-[#102A43]">
                  <img
                    src={cs.image}
                    alt={cs.name}
                    loading="lazy"
                    className="w-full h-full object-cover"
                  />
                  <span className="absolute top-3 left-3 rounded bg-[#102A43]/90 text-white text-[11px] font-semibold px-2.5 py-1">
                    {cs.category}
                  </span>
                </div>
                <div className="p-5 flex-1 flex flex-col">
                  <div className="text-[11px] font-semibold text-[#176B87]">{cs.dateLabel}</div>
                  <h3 className="mt-1 font-display font-bold text-lg text-[#102A43]">{cs.name}</h3>
                  <p className="mt-2 text-xs text-[#486581] leading-relaxed flex-1">{cs.impactSummary}</p>
                  <div className="mt-3 pt-3 border-t border-[#E2E8F0] text-[11.5px] text-[#334E68]">
                    <strong>Reported rain:</strong> {cs.reportedRainfall}
                  </div>
                  <button
                    type="button"
                    onClick={() => handleViewCaseOnMap(cs.lat, cs.lon, cs.name, cs.suggestedRainfallMm)}
                    className="mt-4 inline-flex items-center justify-center gap-1.5 rounded-lg bg-[#F4F7FA] hover:bg-[#176B87] hover:text-white border border-[#DCE5EE] text-[#102A43] text-xs font-semibold px-3.5 py-2 transition-colors"
                  >
                    <MapPin className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>View on Map</span>
                  </button>
                </div>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Bottom CTA */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="rounded-2xl bg-[#102A43] text-white p-8 sm:p-10 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <div className="inline-flex items-center gap-2 text-[#7FDBDA] text-xs font-semibold uppercase tracking-wider">
              <Database className="w-3.5 h-3.5" aria-hidden="true" />
              Live FastAPI Backend Connected
            </div>
            <h2 className="font-display font-bold text-2xl sm:text-3xl">
              Run a Location-Specific Susceptibility Check
            </h2>
            <p className="text-sm text-[#BCCCDC]">
              Pick any point across Greater Chennai Metro, enter 24-hour rainfall, and inspect the exact 7 spatial
              features derived by the backend in real time.
            </p>
          </div>
          <Link
            to="/dashboard"
            className="inline-flex items-center gap-2 rounded-lg bg-[#176B87] hover:bg-[#168AAD] text-white font-semibold px-6 py-3 text-sm shrink-0 transition-colors"
          >
            <span>Open Risk Dashboard</span>
            <ArrowRight className="w-4 h-4" aria-hidden="true" />
          </Link>
        </div>
      </section>
    </div>
  );
};
