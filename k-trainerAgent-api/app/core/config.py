"""
Application configuration using Pydantic Settings
"""
from typing import List, Optional, Union
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings
from pathlib import Path
import os

# 获取项目根目录（k-trainerAgent 所在目录）
PROJECT_ROOT = Path(__file__).parent.parent.parent.resolve()


class Settings(BaseSettings):
    """Application settings"""
    
    # App Settings
    APP_NAME: str = "K-Trainer Agent System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    PORT: int = 8000
    API_V1_STR: str = "/api/v1"
    
    # CORS
    BACKEND_CORS_ORIGINS: List[Union[str, AnyHttpUrl]] = [
        "http://localhost:3000",
        "http://localhost:8080",
        "http://localhost:8188",
        "http://localhost:8198",
    ]
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost/k_trainer_db"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET_NAME: str = "k-trainer-assets"
    MINIO_USE_SSL: bool = False
    
    # LLM Configuration
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4-vision-preview"
    LANGCHAIN_TRACING_V2: bool = True
    LANGCHAIN_API_KEY: Optional[str] = None
    
    # DeepSeek Configuration
    DEEPSEEK_API_KEY: Optional[str] = None
    DEEPSEEK_API_URL: str = "https://api.deepseek.com/v1"
    DEEPSEEK_MODEL: str = "deepseek-chat"
    
    # 豆包 SeedDream 4.5 Configuration (支持图生图)
    SEEDDREAM_API_KEY: Optional[str] = None
    SEEDDREAM_API_URL: str = "https://ark.cn-beijing.volces.com/api/v3"
    SEEDDREAM_MODEL: str = "doubao-seedream-4-5-251128"
    
    # 豆包视觉理解模型 Configuration (用于图像描述生成/打标)
    DOUBAO_VISION_API_KEY: Optional[str] = None  # 视觉理解专用 API Key
    DOUBAO_VISION_API_URL: str = "https://ark.cn-beijing.volces.com/api/v3"
    DOUBAO_VISION_MODEL: str = "doubao-seed-1-8-251228"  # 推理接入点 ID
    
    # Image Generation Service
    IMAGE_GEN_SERVICE_URL: str = "http://localhost:8080"
    IMAGE_GEN_API_KEY: Optional[str] = None
    
    # VLM Service
    VLM_SERVICE_URL: str = "http://localhost:8081"
    VLM_MODEL: str = "Qwen-VL"
    
    # Training Platform
    TRAINING_API_URL: str = "http://localhost:8082"
    TRAINING_API_KEY: Optional[str] = None
    
    # Storage Paths (支持相对路径，相对于 k-trainerAgent 项目根目录)
    STORAGE_ROOT: Path = Path("/data/k-trainer")
    TEMP_DIR: Path = None  # 从 .env 读取，支持相对路径，验证器会转换为 Path
    
    # Worker Settings
    WORKER_CONCURRENCY: int = 4
    TASK_TIME_LIMIT: int = 3600
    TASK_SOFT_TIME_LIMIT: int = 3000
    
    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and v:
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, list):
            return v
        return []
    
    @field_validator("STORAGE_ROOT", mode="before")
    @classmethod
    def validate_storage_root(cls, v: Union[str, Path]) -> Path:
        if isinstance(v, str):
            return Path(v)
        return v
    
    @field_validator("TEMP_DIR", mode="before")
    @classmethod
    def validate_temp_dir(cls, v: Optional[Union[str, Path]]) -> Path:
        """
        验证并解析 TEMP_DIR 路径
        - 如果未设置，使用默认路径 ../k-trainer/datasets（相对于 k-trainerAgent）
        - 如果是相对路径，转换为相对于项目根目录的绝对路径
        - 如果是绝对路径，直接使用
        """
        if v is None or v == "":
            # 默认路径：../k-trainer/datasets（k-trainerAgent 的上级目录下的 k-trainer/datasets）
            default_path = PROJECT_ROOT.parent / "k-trainer" / "datasets"
            print(f"[CONFIG] Using default TEMP_DIR: {default_path}")
            return default_path
        
        if isinstance(v, str):
            path = Path(v)
        else:
            path = v
        
        # 如果是相对路径，转换为相对于项目根目录的绝对路径
        if not path.is_absolute():
            path = (PROJECT_ROOT / path).resolve()
            print(f"[CONFIG] Resolved relative TEMP_DIR to: {path}")
        else:
            print(f"[CONFIG] Using absolute TEMP_DIR: {path}")
        
        return path
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        
    def ensure_directories(self):
        """Ensure required directories exist"""
        self.STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
        self.TEMP_DIR.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()
