"use client";

import "maplibre-gl/dist/maplibre-gl.css";

import {
  type GeoJSONSource,
  Map as MapLibreMap,
  Marker,
  NavigationControl,
  setWorkerUrl,
  type StyleSpecification,
} from "maplibre-gl";
import { useEffect, useRef } from "react";

import { AURORA_RAMP, RATING_COLOR } from "@/lib/colors";
import { RATING_LABEL, formatNumber, nzHour } from "@/lib/format";
import type { Ovation, Score } from "@/lib/types";

// Copied into /public by scripts/copy-maplibre-worker.mjs before dev and build.
setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");

// Self-contained style: Natural Earth land (public domain) clipped to the NZ sector and
// stored in /public, so the map needs no third-party tile service or API key.
const STYLE: StyleSpecification = {
  version: 8,
  sources: {
    land: { type: "geojson", data: "/nz-region-land.geojson" },
  },
  layers: [
    { id: "ocean", type: "background", paint: { "background-color": "#0c1117" } },
    { id: "land", type: "fill", source: "land", paint: { "fill-color": "#2a2d31" } },
    {
      id: "coast",
      type: "line",
      source: "land",
      paint: { "line-color": "#4a4f55", "line-width": 1 },
    },
  ],
};

// Label placement for places that sit close together: side of the dot and vertical nudge (px).
const LABEL: Record<string, { left?: boolean; dy?: number }> = {
  "stewart-island": { left: true, dy: 4 },
  "lake-tekapo": { left: true },
  queenstown: { left: true },
  dunedin: { dy: -6 },
  invercargill: { dy: 6 },
};

// New Zealand plus the part of the oval that can be seen from it (lon/lat).
const NZ_VIEW: [[number, number], [number, number]] = [
  [158, -64],
  [185, -34],
];

type Props = {
  ovation: Ovation | null;
  scores: Score[] | null;
  selected: string | null;
  onSelect: (slug: string) => void;
};

/** OVATION grid points become 1° x 1° cells. Longitudes stay 0-360 so cells east of 180° draw
 *  next to New Zealand instead of wrapping to the far side of the map. */
function ovationCells(ovation: Ovation | null): GeoJSON.FeatureCollection {
  return {
    type: "FeatureCollection",
    features: (ovation?.points ?? []).map(([lon, lat, p]) => ({
      type: "Feature",
      properties: { p },
      geometry: {
        type: "Polygon",
        coordinates: [
          [
            [lon - 0.5, lat - 0.5],
            [lon + 0.5, lat - 0.5],
            [lon + 0.5, lat + 0.5],
            [lon - 0.5, lat + 0.5],
            [lon - 0.5, lat - 0.5],
          ],
        ],
      },
    })),
  };
}

function sightLine(score: Score | undefined): GeoJSON.FeatureCollection {
  const view = score?.best_view;
  if (!score || !view) return { type: "FeatureCollection", features: [] };
  return {
    type: "FeatureCollection",
    features: [
      {
        type: "Feature",
        properties: {},
        geometry: {
          type: "LineString",
          coordinates: [
            [score.lon, score.lat],
            [view.lon, view.lat],
          ],
        },
      },
    ],
  };
}

export default function AuroraMap({ ovation, scores, selected, onSelect }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<MapLibreMap | null>(null);
  const markers = useRef<Marker[]>([]);
  const ready = useRef(false);
  const syncRef = useRef<() => void>(() => {});
  const latest = useRef({ ovation, scores, selected });

  useEffect(() => {
    if (!container.current) return;
    const m = new MapLibreMap({
      container: container.current,
      style: STYLE,
      bounds: NZ_VIEW,
      fitBoundsOptions: { padding: 16 },
      attributionControl: { compact: true, customAttribution: "Natural Earth · NOAA SWPC" },
    });
    m.addControl(new NavigationControl({ showCompass: false }), "top-right");

    const setup = () => {
      if (m.getSource("ovation")) return;
      const stops = AURORA_RAMP.flatMap(([p, color]) => [p, color]);
      m.addSource("ovation", { type: "geojson", data: ovationCells(latest.current.ovation) });
      m.addLayer(
        {
          id: "ovation",
          type: "fill",
          source: "ovation",
          paint: {
            "fill-antialias": false,
            "fill-color": ["interpolate", ["linear"], ["get", "p"], ...stops],
            "fill-opacity": ["interpolate", ["linear"], ["get", "p"], 1, 0.2, 10, 0.5, 50, 0.8],
          },
        },
        "coast",
      );
      m.addSource("sight", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      m.addLayer({
        id: "sight",
        type: "line",
        source: "sight",
        paint: { "line-color": "#efefef", "line-width": 2, "line-dasharray": [2, 2] },
      });
      ready.current = true;
      sync();
    };

    const sync = () => {
      if (!ready.current) return;
      const { ovation, scores, selected } = latest.current;
      (m.getSource("ovation") as GeoJSONSource).setData(ovationCells(ovation));
      const chosen = scores?.find((s) => s.location?.slug === selected);
      (m.getSource("sight") as GeoJSONSource).setData(sightLine(chosen));
    };

    m.on("load", () => {
      m.resize();
      m.fitBounds(NZ_VIEW, { padding: 16, animate: false });
      setup();
    });
    map.current = m;
    syncRef.current = sync;
    return () => {
      markers.current.forEach((mk) => mk.remove());
      m.remove();
      map.current = null;
      ready.current = false;
    };
  }, []);

  // Push new data into the map sources.
  useEffect(() => {
    latest.current = { ovation, scores, selected };
    syncRef.current();
  }, [ovation, scores, selected]);

  // One HTML marker per location: a dot in the rating colour plus the score as text.
  useEffect(() => {
    const m = map.current;
    if (!m || !scores) return;
    markers.current.forEach((mk) => mk.remove());
    markers.current = scores.map((s) => {
      const el = document.createElement("button");
      el.type = "button";
      const { left = false, dy = 0 } = LABEL[s.location?.slug ?? ""] ?? {};
      el.className = `marker${left ? " marker-left" : ""}${
        s.location?.slug === selected ? " marker-selected" : ""
      }`;
      el.setAttribute(
        "aria-label",
        `${s.location?.name}: score ${formatNumber(s.score, 0)}, ${RATING_LABEL[s.rating]}`,
      );
      const dot = document.createElement("span");
      dot.className = "marker-dot";
      dot.style.background = RATING_COLOR[s.rating];
      const text = document.createElement("span");
      text.className = "marker-text";
      text.textContent = `${s.location?.name} · ${formatNumber(s.score, 0)}`;
      el.append(dot, text);
      el.addEventListener("click", () => s.location && onSelect(s.location.slug));
      text.style.transform = `translateY(${dy}px)`;
      return new Marker({
        element: el,
        anchor: left ? "right" : "left",
        offset: [left ? 6 : -6, 0],
      })
        .setLngLat([s.lon, s.lat])
        .addTo(m);
    });
  }, [scores, selected, onSelect]);

  return (
    <section className="card map-card" aria-label="Aurora probability map">
      <div className="map-head">
        <h2>Aurora oval over New Zealand</h2>
        <MapLegend />
      </div>
      <div ref={container} className="map" />
      <p className="hint">
        NOAA OVATION Prime probability of aurora overhead
        {ovation ? `, valid until about ${nzHour(ovation.forecast_time)} NZ time` : ""}. The dashed
        line shows where to look from the selected place.
      </p>
    </section>
  );
}

function MapLegend() {
  return (
    <div className="legend" aria-label="Aurora probability legend">
      <span className="legend-label">Probability</span>
      {AURORA_RAMP.map(([p, color]) => (
        <span key={p} className="legend-step">
          <span className="legend-swatch" style={{ background: color }} />
          {p}%
        </span>
      ))}
    </div>
  );
}
