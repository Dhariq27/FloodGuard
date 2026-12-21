import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { extractApiErrorMessage, fetchHealth, submitPrediction } from '../services/api';
import type {
  AnalyticsSummary,
  HealthResponse,
  Hotspot2005,
  Hotspot2015,
  Hotspot2020,
  PredictResponse,
} from '../types/floodguard';
import type { GeoJsonObject } from 'geojson';

interface SelectedInput {
  latitude: number;
  longitude: number;
  rainfallMm: number;
  label: string;
}

interface FloodGuardContextValue {
  health: HealthResponse | null;
  healthStatus: 'checking' | 'online' | 'degraded' | 'offline';
  refreshHealth: () => Promise<void>;
  dataLoaded: boolean;
  hotspots2015: Hotspot2015[];
  hotspots2005: Hotspot2005[];
  hotspots2020: Hotspot2020[];
  floodExtent2005: GeoJsonObject | null;
  analytics: AnalyticsSummary | null;
  selected: SelectedInput;
  setSelected: (next: Partial<SelectedInput>) => void;
  prediction: PredictResponse | null;
  predictLoading: boolean;
  predictError: string | null;
  runPrediction: (override?: Partial<SelectedInput>) => Promise<PredictResponse | null>;
}

const DEFAULT_SELECTED: SelectedInput = {
  latitude: 13.0213,
  longitude: 80.2231,
  rainfallMm: 75.0,
  label: 'Saidapet',
};

const FloodGuardContext = createContext<FloodGuardContextValue | null>(null);

export const FloodGuardProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthStatus, setHealthStatus] = useState<'checking' | 'online' | 'degraded' | 'offline'>('checking');

  const [dataLoaded, setDataLoaded] = useState(false);
  const [hotspots2015, setHotspots2015] = useState<Hotspot2015[]>([]);
  const [hotspots2005, setHotspots2005] = useState<Hotspot2005[]>([]);
  const [hotspots2020, setHotspots2020] = useState<Hotspot2020[]>([]);
  const [floodExtent2005, setFloodExtent2005] = useState<GeoJsonObject | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);

  const [selected, setSelectedState] = useState<SelectedInput>(DEFAULT_SELECTED);
  const [prediction, setPrediction] = useState<PredictResponse | null>(null);
  const [predictLoading, setPredictLoading] = useState(false);
  const [predictError, setPredictError] = useState<string | null>(null);

  const refreshHealth = useCallback(async () => {
    try {
      const h = await fetchHealth();
      setHealth(h);
      setHealthStatus(h.status === 'ok' && h.model_loaded ? 'online' : 'degraded');
    } catch {
      setHealth(null);
      setHealthStatus('offline');
    }
  }, []);

  useEffect(() => {
    void refreshHealth();
    const timer = window.setInterval(() => {
      void refreshHealth();
    }, 30000);
    return () => window.clearInterval(timer);
  }, [refreshHealth]);

  useEffect(() => {
    let active = true;
    Promise.all([
      fetch('/data/hotspots_2015.json').then((r) => r.json()),
      fetch('/data/hotspots_irs_2005.json').then((r) => r.json()),
      fetch('/data/hotspots_nem2020.json').then((r) => r.json()),
      fetch('/data/flood_extent_2005.geojson').then((r) => r.json()),
      fetch('/data/analytics_summary.json').then((r) => r.json()),
    ])
      .then(([h15, h05, h20, ext05, sum]) => {
        if (!active) return;
        setHotspots2015(h15);
        setHotspots2005(h05);
        setHotspots2020(h20);
        setFloodExtent2005(ext05);
        setAnalytics(sum);
        setDataLoaded(true);
      })
      .catch(() => {
        if (active) setDataLoaded(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const setSelected = useCallback((next: Partial<SelectedInput>) => {
    setSelectedState((prev) => ({ ...prev, ...next }));
  }, []);

  const runPrediction = useCallback(
    async (override?: Partial<SelectedInput>): Promise<PredictResponse | null> => {
      const target = { ...selected, ...override };
      if (override) setSelectedState(target);

      if (Number.isNaN(target.latitude) || Number.isNaN(target.longitude) || Number.isNaN(target.rainfallMm)) {
        setPredictError('Please enter valid numeric values for latitude, longitude, and rainfall.');
        return null;
      }
      if (target.rainfallMm < 0) {
        setPredictError('24-hour rainfall must be a non-negative number (>= 0 mm).');
        return null;
      }

      setPredictLoading(true);
      setPredictError(null);
      try {
        const res = await submitPrediction({
          latitude: target.latitude,
          longitude: target.longitude,
          rainfall_24h_mm: target.rainfallMm,
        });
        setPrediction(res);
        setHealthStatus('online');
        return res;
      } catch (err) {
        setPredictError(extractApiErrorMessage(err));
        return null;
      } finally {
        setPredictLoading(false);
      }
    },
    [selected]
  );

  return (
    <FloodGuardContext.Provider
      value={{
        health,
        healthStatus,
        refreshHealth,
        dataLoaded,
        hotspots2015,
        hotspots2005,
        hotspots2020,
        floodExtent2005,
        analytics,
        selected,
        setSelected,
        prediction,
        predictLoading,
        predictError,
        runPrediction,
      }}
    >
      {children}
    </FloodGuardContext.Provider>
  );
};

export function useFloodGuard(): FloodGuardContextValue {
  const ctx = useContext(FloodGuardContext);
  if (!ctx) throw new Error('useFloodGuard must be used inside FloodGuardProvider');
  return ctx;
}
