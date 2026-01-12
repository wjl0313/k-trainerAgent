"""
K-Trainer Agent System - Main FastAPI Application
"""
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from app.core.config import settings
from app.api.v1.router import api_router
from app.core.logging import setup_logging

# Setup logging
setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager
    """
    # Startup
    print(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    print(f"📡 API Server: http://localhost:{settings.PORT}")
    print(f"📚 API Docs: http://localhost:{settings.PORT}/docs")
    
    # Print storage configuration
    print(f"\n📁 Storage Configuration:")
    print(f"   TEMP_DIR: {settings.TEMP_DIR}")
    print(f"   Projects: {settings.TEMP_DIR / 'projects'}")
    
    # Check DeepSeek configuration
    if settings.DEEPSEEK_API_KEY:
        print("✅ DeepSeek API: Configured (Real AI responses enabled)")
    else:
        print("⚠️  DeepSeek API: Not configured (Using mock responses)")
        print("   To enable real AI responses:")
        print("   1. Copy .env.example to .env")
        print("   2. Add your DEEPSEEK_API_KEY to .env")
        print("   3. Restart the server")
    
    # Initialize services here
    # await init_database()
    # await init_minio()
    # await init_celery()
    
    yield
    
    # Shutdown
    print("👋 Shutting down application")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(api_router, prefix=settings.API_V1_STR)

# Mount static files for projects (包含原始图片和生成图片)
projects_dir = settings.TEMP_DIR / "projects"
print(f"[INFO] Ensuring projects directory exists: {projects_dir}")
projects_dir.mkdir(parents=True, exist_ok=True)
print(f"[INFO] ✅ Projects directory ready: {projects_dir}")
app.mount("/projects", StaticFiles(directory=str(projects_dir)), name="projects")

# 保留 /temp 挂载以兼容旧版本
app.mount("/temp", StaticFiles(directory=str(settings.TEMP_DIR)), name="temp")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=settings.DEBUG,
        # 并发优化配置
        workers=1,  # 单进程模式（开发环境），生产环境可增加到 CPU 核心数
        limit_concurrency=100,  # 最大并发连接数
        timeout_keep_alive=120,  # 保持连接超时时间（秒）
        limit_max_requests=10000,  # 单个worker最大请求数（防止内存泄漏）
        access_log=True,  # 启用访问日志
        log_level="info"  # 日志级别
    )
