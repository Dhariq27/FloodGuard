import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { Layers } from 'lucide-react';
import { useFloodGuard } from '../context/FloodGuardContext';

interface ChennaiMapProps {
  heightClass?: string;
  interactiveSelect?: boolean;
  showLayerControls?: boolean;
  onSelectPoint?: (lat: number, lon: number, label?: string) => void;
  defaultLayers?: {
    extent2005?: boolean;
    hotspots2015?: boolean;
    depths2005?: boolean;
    nem2020?: boolean;
  };
}

const VULN_COLOR: Record<string, string> = {
  Low: '#2E7D32',
  Medium: '#F9A825',
  High: '#C62828',
};

export const ChennaiMap: React.FC<ChennaiMapProps> = ({
  heightClass = 'h-[520px]',
  interactiveSelect = true,
  showLayerControls = true,
  onSelectPoint,
  defaultLayers,
}) => {
  const { hotspots2015, hotspots2005, hotspots2020, floodExtent2005, selected, prediction } =
    useFloodGuard();

  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const selectedMarkerRef = useRef<L.Marker | null>(null);
  const layerGroupsRef = useRef<{
    extent2005: L.LayerGroup;
    hotspots2015: L.LayerGroup;
    depths2005: L.LayerGroup;
    nem2020: L.LayerGroup;
  } | null>(null);

  const [layers, setLayers] = useState({
    extent2005: defaultLayers?.extent2005 ?? true,
    hotspots2015: defaultLayers?.hotspots2015 ?? true,
    depths2005: defaultLayers?.depths2005 ?? false,
    nem2020: defaultLayers?.nem2020 ?? false,
  });
  const [controlsOpen, setControlsOpen] = useState(false);

  // Initialize Leaflet map once
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: [selected.latitude, selected.longitude],
      zoom: 12,
      minZoom: 9,
      maxZoom: 18,
      zoomControl: true,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
    }).addTo(map);

    // Subtle model domain boundary outline (Greater Chennai Metro bbox)
    L.rectangle(
      [
        [12.5, 79.5],
        [13.7, 80.5],
      ],
      {
        color: '#102A43',
        weight: 1.5,
        dashArray: '6 6',
        fill: false,
        opacity: 0.45,
        interactive: false,
      }
    ).addTo(map);

    layerGroupsRef.current = {
      extent2005: L.layerGroup(),
      hotspots2015: L.layerGroup(),
      depths2005: L.layerGroup(),
      nem2020: L.layerGroup(),
    };

    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
      selectedMarkerRef.current = null;
      layerGroupsRef.current = null;
    };
  }, []);

  // Wire map click handler
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !interactiveSelect) return;

    const handleClick = (e: L.LeafletMouseEvent) => {
      const lat = Number(e.latlng.lat.toFixed(4));
      const lon = Number(e.latlng.lng.toFixed(4));
      if (onSelectPoint) onSelectPoint(lat, lon, 'Selected on Map');
    };
    map.on('click', handleClick);
    return () => {
      map.off('click', handleClick);
    };
  }, [interactiveSelect, onSelectPoint]);

  // Populate historical reference layers once loaded
  useEffect(() => {
    const groups = layerGroupsRef.current;
    if (!groups) return;

    groups.extent2005.clearLayers();
    if (floodExtent2005) {
      L.geoJSON(floodExtent2005, {
        style: {
          color: '#168AAD',
          weight: 1,
          fillColor: '#168AAD',
          fillOpacity: 0.28,
        },
        onEachFeature: (_feat, layer) => {
          layer.bindPopup(
            '<div style="font-weight:700;color:#102A43">2005 IRS Flood Extent</div>' +
              '<div style="font-size:12px;color:#486581">Historical inundation polygon used as pre-event spatial feature.</div>'
          );
        },
      }).addTo(groups.extent2005);
    }

    groups.hotspots2015.clearLayers();
    hotspots2015.forEach((h) => {
      const color = VULN_COLOR[h.vuln3] || '#176B87';
      L.circleMarker([h.lat, h.lon], {
        radius: 5,
        color: '#FFFFFF',
        weight: 1,
        fillColor: color,
        fillOpacity: 0.88,
      })
        .bindPopup(
          `<div style="font-weight:700;color:#102A43;margin-bottom:2px">${escapeHtml(h.name)}</div>` +
            `<div style="font-size:12px;color:#486581;margin-bottom:4px">${escapeHtml(h.adminArea)} · ${escapeHtml(h.subArea)}</div>` +
            `<div style="font-size:12px"><b>2015 Tier:</b> <span style="color:${color};font-weight:700">${h.vuln4}</span></div>` +
            `<div style="font-size:12px"><b>In 2005 Extent:</b> ${h.inFlood2005 ? 'Yes (0 m)' : `No (${h.distFlood2005M.toFixed(0)} m)`}</div>` +
            `<div style="font-size:11px;color:#627D98;margin-top:4px">Historical hotspot (${h.source.replace('hotspots_', '')})</div>`
        )
        .addTo(groups.hotspots2015);
    });

    groups.depths2005.clearLayers();
    hotspots2005.forEach((h) => {
      const r = Math.min(11, Math.max(4, 3 + h.depth * 1.1));
      L.circleMarker([h.lat, h.lon], {
        radius: r,
        color: '#102A43',
        weight: 1,
        fillColor: '#176B87',
        fillOpacity: 0.72,
      })
        .bindPopup(
          `<div style="font-weight:700;color:#102A43">${escapeHtml(h.name)}</div>` +
            `<div style="font-size:12px;color:#486581"><b>2005 IRS Depth:</b> ${h.depth} units</div>` +
            `<div style="font-size:11px;color:#627D98">Surveyed reference point (pre-event)</div>`
        )
        .addTo(groups.depths2005);
    });

    groups.nem2020.clearLayers();
    hotspots2020.forEach((h) => {
      L.circleMarker([h.lat, h.lon], {
        radius: 5.5,
        color: '#FFFFFF',
        weight: 1.2,
        fillColor: '#102A43',
        fillOpacity: 0.9,
      })
        .bindPopup(
          `<div style="font-weight:700;color:#102A43">${escapeHtml(h.name)}</div>` +
            `<div style="font-size:11px;color:#627D98">NEM 2020 hotspot (presence-only validation layer)</div>`
        )
        .addTo(groups.nem2020);
    });
  }, [floodExtent2005, hotspots2015, hotspots2005, hotspots2020]);

  // Toggle visibility of layers
  useEffect(() => {
    const map = mapRef.current;
    const groups = layerGroupsRef.current;
    if (!map || !groups) return;

    (Object.keys(layers) as Array<keyof typeof layers>).forEach((k) => {
      const grp = groups[k];
      if (layers[k]) {
        if (!map.hasLayer(grp)) grp.addTo(map);
      } else {
        if (map.hasLayer(grp)) map.removeLayer(grp);
      }
    });
  }, [layers, floodExtent2005, hotspots2015, hotspots2005, hotspots2020]);

  // Update selected marker & pan smoothly
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    const matchColor =
      prediction?.overall_risk.overall_risk === 'High'
        ? '#C62828'
        : prediction?.overall_risk.overall_risk === 'Medium'
          ? '#F9A825'
          : prediction?.overall_risk.overall_risk === 'Low'
            ? '#2E7D32'
            : '#102A43';

    const icon = L.divIcon({
      className: '',
      html: `<div style="width:26px;height:26px;border-radius:9999px;background:${matchColor};border:3px solid #FFFFFF;box-shadow:0 3px 10px rgba(16,42,67,0.45);display:flex;align-items:center;justify-content:center;"><div style="width:7px;height:7px;border-radius:9999px;background:#FFFFFF;"></div></div>`,
      iconSize: [26, 26],
      iconAnchor: [13, 13],
    });

    if (!selectedMarkerRef.current) {
      selectedMarkerRef.current = L.marker([selected.latitude, selected.longitude], { icon }).addTo(map);
    } else {
      selectedMarkerRef.current.setLatLng([selected.latitude, selected.longitude]);
      selectedMarkerRef.current.setIcon(icon);
    }

    selectedMarkerRef.current.bindPopup(
      `<div style="font-weight:700;color:#102A43">${escapeHtml(selected.label)}</div>` +
        `<div style="font-size:12px;color:#486581">${selected.latitude.toFixed(4)}°N, ${selected.longitude.toFixed(4)}°E</div>` +
        (prediction
          ? `<div style="font-size:12px;margin-top:4px"><b>Overall:</b> ${prediction.overall_risk.overall_risk} · <b>Score:</b> ${prediction.susceptibility.relative_score_high.toFixed(3)}</div>`
          : `<div style="font-size:11px;color:#627D98;margin-top:2px">Click Predict Risk to assess</div>`)
    );

    map.panTo([selected.latitude, selected.longitude], { animate: true, duration: 0.45 });
  }, [selected.latitude, selected.longitude, selected.label, prediction]);

  return (
    <div className={`relative w-full ${heightClass} rounded-xl overflow-hidden border border-[#DCE5EE] bg-[#E6EEF5]`}>
      <div ref={containerRef} className="w-full h-full" aria-label="Interactive Chennai Flood Risk Map" />

      {/* Layer toggle control */}
      {showLayerControls && (
        <div className="absolute top-3 right-3 z-[400] flex flex-col items-end gap-2">
          <button
            type="button"
            onClick={() => setControlsOpen((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-white px-3 py-2 text-xs font-semibold text-[#102A43] border border-[#DCE5EE] shadow-md hover:bg-[#F4F7FA]"
          >
            <Layers className="w-3.5 h-3.5 text-[#176B87]" aria-hidden="true" />
            <span>Layers</span>
          </button>

          {controlsOpen && (
            <div className="bg-white rounded-xl border border-[#DCE5EE] shadow-lg p-3 w-60 text-xs space-y-2.5">
              <div className="font-bold text-[#102A43] text-[11px] uppercase tracking-wider">
                Historical Reference Layers
              </div>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={layers.extent2005}
                  onChange={(e) => setLayers((l) => ({ ...l, extent2005: e.target.checked }))}
                  className="accent-[#168AAD]"
                />
                <span className="w-3 h-3 rounded-sm bg-[#168AAD]/40 border border-[#168AAD]" />
                <span>2005 IRS Flood Extent (235)</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={layers.hotspots2015}
                  onChange={(e) => setLayers((l) => ({ ...l, hotspots2015: e.target.checked }))}
                  className="accent-[#176B87]"
                />
                <span className="w-3 h-3 rounded-full bg-[#C62828]" />
                <span>2015 Hotspots (658)</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={layers.depths2005}
                  onChange={(e) => setLayers((l) => ({ ...l, depths2005: e.target.checked }))}
                  className="accent-[#176B87]"
                />
                <span className="w-3 h-3 rounded-full bg-[#176B87] border border-[#102A43]" />
                <span>2005 Depth Points (200)</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={layers.nem2020}
                  onChange={(e) => setLayers((l) => ({ ...l, nem2020: e.target.checked }))}
                  className="accent-[#102A43]"
                />
                <span className="w-3 h-3 rounded-full bg-[#102A43]" />
                <span>NEM 2020 Validation (53)</span>
              </label>
            </div>
          )}
        </div>
      )}

      {/* Map legend */}
      <div className="absolute bottom-3 left-3 z-[400] bg-white/95 backdrop-blur-sm rounded-lg border border-[#DCE5EE] shadow-md px-3 py-2 text-[11px] text-[#102A43] max-w-[92%]">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 font-medium">
          <span className="inline-flex items-center gap-1">
            <span className="w-2.5 h-2.5 rounded-full bg-[#2E7D32]" /> Low
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-2.5 h-2.5 rounded-full bg-[#F9A825]" /> Medium
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-2.5 h-2.5 rounded-full bg-[#C62828]" /> High
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-2.5 h-2.5 rounded-sm bg-[#168AAD]/40 border border-[#168AAD]" /> 2005 Extent
          </span>
          {interactiveSelect && (
            <span className="text-[#486581] hidden sm:inline">· Click map to select coordinates</span>
          )}
        </div>
      </div>
    </div>
  );
};

function escapeHtml(value: string): string {
  return value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
