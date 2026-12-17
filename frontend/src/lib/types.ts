// Shapes returned by the Aurora NZ API (backend/app/schemas.py).

export interface SolarWind {
  time: string;
  source: string | null;
  speed: number | null;
  density: number | null;
  temperature: number | null;
  bx: number | null;
  by: number | null;
  bz: number | null;
  bt: number | null;
}

export interface Kp {
  time: string;
  kp: number;
  kind: "observed" | "estimated" | "predicted" | string;
  noaa_scale: string | null;
}

export interface Now {
  solar_wind: SolarWind | null;
  kp_latest: Kp | null;
  kp_max_next_24h: Kp | null;
  ovation_observation_time: string | null;
  ovation_forecast_time: string | null;
}

export interface Location {
  slug: string;
  name: string;
  lat: number;
  lon: number;
  note: string;
}

export type Rating = "unlikely" | "possible" | "good" | "excellent";

export interface Score {
  lat: number;
  lon: number;
  at: string;
  location: Location | null;
  score: number;
  rating: Rating;
  geomagnetic: number;
  darkness: number;
  moon: number;
  cloud: number;
  sun_elevation: number;
  moon_elevation: number;
  moon_illumination: number;
  cloud_cover: number | null;
  best_view: {
    lat: number;
    lon: number;
    probability: number;
    distance_km: number;
    elevation_deg: number;
  } | null;
  ovation_observation_time: string | null;
}

export interface Ovation {
  observation_time: string;
  forecast_time: string;
  points: [number, number, number][];
}

export interface KpForecast {
  issued_at: string;
  model: string;
  last_observed: { time: string; kp: number };
  forecast: { time: string; kp: number; p_storm: number }[];
  summary: {
    peak_kp: number;
    peak_time: string;
    max_storm_probability: number;
    aurora_level: string;
    aurora_message: string;
  };
}
