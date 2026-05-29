from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):

    # App
    APP_NAME: str = "Healance API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "sqlite:///./healance.db"

    # JWT
    SECRET_KEY: str = "healance-super-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    # Supabase
    SUPABASE_URL: str
    SUPABASE_KEY: str

    # MQTT
    MQTT_BROKER: str = "broker.hivemq.com"
    MQTT_PORT: int = 1883
    MQTT_TOPIC_BASE: str = "blinkiot/#"
    MQTT_KEEPALIVE: int = 60
    MQTT_CLIENT_ID_PREFIX: str = "healance"
    MQTT_USERNAME: str = ""
    MQTT_PASSWORD: str = ""
    MQTT_USE_TLS: bool = False

    # AI thresholds
    HR_DANGER_THRESHOLD: float = 130
    HR_STRESS_THRESHOLD: float = 110
    HR_FATIGUE_THRESHOLD: float = 55
    TEMP_DANGER_THRESHOLD: float = 38.5
    TEMP_STRESS_THRESHOLD: float = 37.8

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]


settings = Settings()