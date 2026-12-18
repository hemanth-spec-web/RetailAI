import os
from typing import List, Union
from pydantic_settings import BaseSettings
from pydantic import ConfigDict, field_validator, model_validator


class Settings(BaseSettings):
    model_config = ConfigDict(case_sensitive=True, env_file='.env', extra='ignore')

    PROJECT_NAME: str = 'Retail AI'
    API_V1_STR: str = '/api/v1'
    ENVIRONMENT: str = 'development' # development | demo | production
    
    # Security & Authentication
    SECRET_KEY: str = 'retail-ai-super-secret-key-change-in-production'
    RTSP_ENCRYPTION_KEY: str = ''
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    ALGORITHM: str = 'HS256'
    
    # Database Configuration (supports SQLite and PostgreSQL)
    DATABASE_URL: str = 'sqlite+aiosqlite:///./data/retail_ai.db'
    
    # Logging Configuration
    LOG_LEVEL: str = 'INFO' # DEBUG | INFO | WARNING | ERROR
    
    # Demo & Simulation Mode
    DEMO_MODE: bool = True
    DEMO_STORE_NAME: str = 'ABC Supermarket'
    CV_FRAME_RATE: int = 5
    SIMULATED_VIDEO_STREAM: bool = True

    # AI Business Assistant Configuration
    AI_PROVIDER: str = 'gemini'
    GEMINI_API_KEY: str = ''
    AI_MODEL: str = 'gemini-1.5-flash'
    AI_TEMPERATURE: float = 0.1
    AI_MAX_OUTPUT_TOKENS: int = 1000
    AI_MAX_TOOL_CALLS: int = 6

    # Computer Vision & Real Camera Pipeline Configuration
    CV_ENABLED: bool = False
    CV_SOURCE_TYPE: str = 'simulated' # simulated | local_video | webcam | rtsp | synthetic
    CV_VIDEO_PATH: str = ''
    CV_RTSP_URL: str = ''
    CV_CAMERA_DEVICE_INDEX: int = 0
    CV_MODEL: str = 'yolov8n.pt'
    CV_CONFIDENCE_THRESHOLD: float = 0.40
    CV_IOU_THRESHOLD: float = 0.50
    CV_FRAME_SKIP: int = 2
    CV_INFERENCE_WIDTH: int = 640
    CV_TRACKER: str = 'bytetrack'
    CV_MAX_TRACK_AGE: int = 30
    CV_DEVICE: str = 'cpu' # cpu | cuda:0 | mps
    MAX_CONCURRENT_CAMERAS: int = 8

    # POS Integration Configuration
    POS_PROVIDER: str = 'generic_rest' # generic_rest | csv_import | square | toast
    POS_API_URL: str = ''
    POS_API_KEY: str = ''
    POS_API_SECRET: str = ''

    # Rate Limiting Configuration (Requests per minute)
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_LOGIN_PER_MIN: int = 10
    RATE_LIMIT_AI_PER_MIN: int = 30
    RATE_LIMIT_POS_IMPORT_PER_MIN: int = 20
    RATE_LIMIT_CAMERAS_PER_MIN: int = 60

    # Data Retention & Privacy Configuration
    DATA_RETENTION_DAYS_RAW_TELEMETRY: int = 30
    DATA_RETENTION_DAYS_AUDIT_LOGS: int = 90
    PERSIST_RAW_VIDEO: bool = False

    BACKEND_CORS_ORIGINS: Union[List[str], str] = [
        'http://localhost:5173',
        'http://localhost:3000',
        'http://127.0.0.1:5173',
        'http://localhost:4173',
        '*'
    ]

    @field_validator('BACKEND_CORS_ORIGINS', mode='before')
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith('['):
            return [i.strip() for i in v.split(',') if i.strip()]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    @model_validator(mode='after')
    def validate_production_security(self) -> 'Settings':
        env = self.ENVIRONMENT.lower().strip()
        if env == 'production':
            # 1. Enforce strong production SECRET_KEY
            if (
                self.SECRET_KEY == 'retail-ai-super-secret-key-change-in-production'
                or len(self.SECRET_KEY) < 32
                or self.SECRET_KEY.lower() in ['change-me', 'secret', 'admin', 'password', '12345678', 'production-secret']
            ):
                raise ValueError(
                    'FATAL: Insecure or default SECRET_KEY detected for production environment. '
                    'A cryptographically secure key with at least 32 characters is required.'
                )

            # 2. Forbid wildcard CORS in production
            cors_list = self.BACKEND_CORS_ORIGINS if isinstance(self.BACKEND_CORS_ORIGINS, list) else [self.BACKEND_CORS_ORIGINS]
            if '*' in cors_list:
                raise ValueError(
                    'FATAL: Wildcard CORS origin ("*") is strictly forbidden in production. '
                    'Specify explicit frontend origin domains in BACKEND_CORS_ORIGINS.'
                )

            # 3. Warn or enforce raw video retention safety
            if self.PERSIST_RAW_VIDEO:
                raise ValueError(
                    'FATAL: PERSIST_RAW_VIDEO cannot be enabled in production without explicit compliance authorization.'
                )
        return self


settings = Settings()
