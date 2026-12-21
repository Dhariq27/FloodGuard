import React, { useState } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  BookOpen,
  Crosshair,
  Home,
  Info,
  LayoutDashboard,
  Map as MapIcon,
  Menu,
  RefreshCw,
  X,
} from 'lucide-react';
import { FloodGuardLogo } from './FloodGuardLogo';
import { useFloodGuard } from '../context/FloodGuardContext';

const NAV_ITEMS = [
  { to: '/', label: 'Home', icon: Home },
  { to: '/dashboard', label: 'Risk Dashboard', icon: LayoutDashboard },
  { to: '/map', label: 'Interactive Flood Map', icon: MapIcon },
  { to: '/assess', label: 'Location Assessment', icon: Crosshair },
  { to: '/case-studies', label: 'Historical Case Studies', icon: BookOpen },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/about', label: 'About FloodGuard', icon: Info },
];

const StatusPill: React.FC = () => {
  const { healthStatus, health, refreshHealth } = useFloodGuard();
  const cfg = {
    online: {
      dot: 'bg-[#2E7D32]',
      bg: 'bg-[#E8F5E9] text-[#2E7D32] border-[#A5D6A7]',
      label: `API Online · ${health?.model_name ?? 'RF V2'}`,
    },
    degraded: {
      dot: 'bg-[#F9A825]',
      bg: 'bg-[#FFF8E1] text-[#8C5B00] border-[#F9A825]',
      label: 'API Degraded',
    },
    offline: {
      dot: 'bg-[#C62828]',
      bg: 'bg-[#FFEBEE] text-[#C62828] border-[#EF9A9A]',
      label: 'API Offline',
    },
    checking: {
      dot: 'bg-[#168AAD] animate-pulse',
      bg: 'bg-[#E6F4F8] text-[#176B87] border-[#B2D8E5]',
      label: 'Checking API…',
    },
  }[healthStatus];

  return (
    <button
      type="button"
      onClick={() => void refreshHealth()}
      title="Click to refresh FastAPI /health status"
      className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-semibold transition-opacity hover:opacity-85 ${cfg.bg}`}
    >
      <span className={`w-2 h-2 rounded-full ${cfg.dot}`} aria-hidden="true" />
      <span>{cfg.label}</span>
      <RefreshCw className="w-3 h-3 opacity-70" aria-hidden="true" />
    </button>
  );
};

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const location = useLocation();
  const isHome = location.pathname === '/';

  if (isHome) {
    return (
      <div className="min-h-screen flex flex-col bg-[#F4F7FA]">
        <header className="sticky top-0 z-40 bg-[#102A43]/95 backdrop-blur border-b border-white/10">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
            <Link to="/" className="shrink-0">
              <FloodGuardLogo variant="light" />
            </Link>

            <nav aria-label="Primary" className="hidden lg:flex items-center gap-1">
              {NAV_ITEMS.slice(1).map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `px-3 py-2 rounded-lg text-sm font-medium transition-colors whitespace-nowrap ${
                      isActive
                        ? 'bg-[#176B87] text-white'
                        : 'text-[#D9E2EC] hover:bg-white/10 hover:text-white'
                    }`
                  }
                >
                  {item.label.replace('Interactive ', '').replace('Historical ', '').replace(' FloodGuard', '')}
                </NavLink>
              ))}
            </nav>

            <div className="flex items-center gap-3">
              <div className="hidden sm:block">
                <StatusPill />
              </div>
              <button
                type="button"
                aria-label="Toggle navigation menu"
                onClick={() => setDrawerOpen((v) => !v)}
                className="lg:hidden p-2 rounded-lg text-white hover:bg-white/10"
              >
                {drawerOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </button>
            </div>
          </div>

          {drawerOpen && (
            <nav aria-label="Mobile" className="lg:hidden bg-[#0A1C2E] border-t border-white/10 px-4 py-3 space-y-1">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === '/'}
                    onClick={() => setDrawerOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium ${
                        isActive ? 'bg-[#176B87] text-white' : 'text-[#D9E2EC] hover:bg-white/10'
                      }`
                    }
                  >
                    <Icon className="w-4 h-4" aria-hidden="true" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
              <div className="pt-2 px-3">
                <StatusPill />
              </div>
            </nav>
          )}
        </header>

        <main className="flex-1">{children}</main>

        <footer className="bg-[#102A43] text-[#BCCCDC] border-t border-white/10">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 text-xs">
            <div className="space-y-1">
              <div className="font-semibold text-white text-sm">FloodGuard — Urban Flood Intelligence Prototype</div>
              <p className="max-w-2xl leading-relaxed">
                Historical flood susceptibility &amp; rainfall severity prototype for Greater Chennai using Random Forest V2
                (7 pre-event spatial features) and IMD/SRG rainfall rules. Not a validated real-time flood warning system.
              </p>
            </div>
            <div className="flex items-center gap-4 shrink-0">
              <Link to="/about" className="hover:text-white underline underline-offset-2">
                Methodology &amp; Limitations
              </Link>
              <Link to="/dashboard" className="px-3 py-1.5 rounded-md bg-[#176B87] text-white font-semibold hover:bg-[#12566D]">
                Open Dashboard
              </Link>
            </div>
          </div>
        </footer>
      </div>
    );
  }

  // Executive sidebar layout for operational pages
  return (
    <div className="min-h-screen flex bg-[#F4F7FA]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-64 lg:shrink-0 bg-[#102A43] text-white sticky top-0 h-screen">
        <div className="h-16 px-5 flex items-center border-b border-white/10">
          <Link to="/">
            <FloodGuardLogo variant="light" />
          </Link>
        </div>

        <nav aria-label="Dashboard Navigation" className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-[#176B87] text-white shadow-sm'
                      : 'text-[#BCCCDC] hover:bg-white/10 hover:text-white'
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-white/10 text-[11px] text-[#9FB3C8] space-y-2">
          <div className="flex items-center gap-1.5 text-white font-semibold">
            <Activity className="w-3.5 h-3.5 text-[#7FDBDA]" aria-hidden="true" />
            <span>Model: Random Forest V2</span>
          </div>
          <p className="leading-relaxed">
            Prototype for historical susceptibility among reported hotspots (7 features). Not real-time emergency guidance.
          </p>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-[#0A1C2E]/60" onClick={() => setDrawerOpen(false)} />
          <aside className="relative w-72 max-w-[85vw] bg-[#102A43] text-white flex flex-col h-full shadow-xl">
            <div className="h-16 px-5 flex items-center justify-between border-b border-white/10">
              <FloodGuardLogo variant="light" />
              <button
                type="button"
                aria-label="Close navigation menu"
                onClick={() => setDrawerOpen(false)}
                className="p-1.5 rounded-lg hover:bg-white/10"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <nav aria-label="Mobile Dashboard Navigation" className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === '/'}
                    onClick={() => setDrawerOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium ${
                        isActive ? 'bg-[#176B87] text-white' : 'text-[#BCCCDC] hover:bg-white/10 hover:text-white'
                      }`
                    }
                  >
                    <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </nav>
          </aside>
        </div>
      )}

      {/* Main content area */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 h-16 bg-white border-b border-[#DCE5EE] px-4 sm:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              aria-label="Open navigation menu"
              onClick={() => setDrawerOpen(true)}
              className="lg:hidden p-2 rounded-lg text-[#102A43] hover:bg-[#F4F7FA]"
            >
              <Menu className="w-5 h-5" />
            </button>
            <span className="font-display font-bold text-[#102A43] text-sm sm:text-base truncate">
              {NAV_ITEMS.find((i) => i.to === location.pathname)?.label ?? 'FloodGuard'}
            </span>
            <span className="hidden md:inline-flex items-center rounded bg-[#EDF2F7] px-2 py-0.5 text-[11px] font-medium text-[#486581]">
              Prototype · Greater Chennai
            </span>
          </div>
          <div className="flex items-center gap-3 shrink-0">
            <StatusPill />
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-[1600px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
