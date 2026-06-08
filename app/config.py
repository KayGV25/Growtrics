import os

class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "Growtrics Video Service")
    API_PREFIX: str = os.getenv("API_PREFIX", "/api/v1")
    DEBUG: bool = os.getenv("DEBUG", "False").lower() in ("1", "true", "yes")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    ARTIFACTS_DIR: str = os.getenv("ARTIFACTS_DIR", "./artifacts")
    MAX_CONCURRENT_JOBS: int = int(os.getenv("MAX_CONCURRENT_JOBS", "5"))

    VIDEO_PROVIDER: str = os.getenv("VIDEO_PROVIDER", "mock")
    MAX_GENERATION_TIME_SECONDS: int = int(os.getenv("MAX_GENERATION_TIME_SECONDS", "300"))
    STAGE_TIMEOUT_SECONDS: int = int(os.getenv("STAGE_TIMEOUT_SECONDS", "120"))


settings = Settings()
