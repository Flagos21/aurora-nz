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

    # Optional: base URL of the kp-forecast service (LSTM Kp forecast), e.g. http://kp:8000
    kp_forecast_url: str | None = None
    kp_forecast_ttl_s: float = 300.0

    # Optional: Telegram alerts. Without a token the bot and alerts are disabled.
    telegram_bot_token: str | None = None
    telegram_api_url: str = "https://api.telegram.org"
    alert_interval_s: int = 300
    alert_cooldown_hours: float = 6.0
    dashboard_url: str | None = None  # linked from alert messages


@lru_cache
def get_settings() -> Settings:
    return Settings()
