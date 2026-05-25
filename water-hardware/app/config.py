from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "water-hardware"
    APP_PORT: int = 8000

    WATER_SERVER_URL: str = "http://localhost:8080"
    WATER_SERVER_TIMEOUT: float = 10.0

    MACHINE_ID: str = "MACHINE-001"
    FLOW_RATE_ML_PER_SEC: int = 500

    class Config:
        env_file = ".env"


settings = Settings()
