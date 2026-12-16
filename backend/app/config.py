from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AURORA_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./aurora.db"
    swpc_base_url: str = "https://services.swpc.noaa.gov"
    open_meteo_url: str = "https://api.open-meteo.com/v1/forecast"
    http_timeout_s: float = 20.0

    # Worker intervals, in seconds.
    solar_wind_interval_s: int = 60
    kp_interval_s: int = 900
    ovation_interval_s: int = 300

    # Southern-hemisphere OVATION points poleward of this latitude are stored.
    ovation_max_latitude: float = -30.0

    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
