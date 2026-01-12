"""
System status endpoints
"""
from fastapi import APIRouter
from typing import Dict, Any
import psutil
from datetime import datetime

from app.core.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    """
    Health check endpoint
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/system")
async def system_status() -> Dict[str, Any]:
    """
    Get system resource status
    """
    cpu_percent = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(str(settings.STORAGE_ROOT))
    
    return {
        "cpu": {
            "usage_percent": cpu_percent,
            "cores": psutil.cpu_count()
        },
        "memory": {
            "total_gb": round(memory.total / (1024**3), 2),
            "used_gb": round(memory.used / (1024**3), 2),
            "available_gb": round(memory.available / (1024**3), 2),
            "percent": memory.percent
        },
        "disk": {
            "total_gb": round(disk.total / (1024**3), 2),
            "used_gb": round(disk.used / (1024**3), 2),
            "free_gb": round(disk.free / (1024**3), 2),
            "percent": disk.percent
        },
        "storage_path": str(settings.STORAGE_ROOT)
    }


@router.get("/gpu")
async def gpu_status():
    """
    Get GPU status if available
    """
    try:
        import nvidia_ml_py as nvml
        
        nvml.nvmlInit()
        device_count = nvml.nvmlDeviceGetCount()
        
        gpus = []
        for i in range(device_count):
            handle = nvml.nvmlDeviceGetHandleByIndex(i)
            name = nvml.nvmlDeviceGetName(handle).decode('utf-8')
            memory = nvml.nvmlDeviceGetMemoryInfo(handle)
            utilization = nvml.nvmlDeviceGetUtilizationRates(handle)
            
            gpus.append({
                "index": i,
                "name": name,
                "memory": {
                    "total_gb": round(memory.total / (1024**3), 2),
                    "used_gb": round(memory.used / (1024**3), 2),
                    "free_gb": round(memory.free / (1024**3), 2)
                },
                "utilization": {
                    "gpu": utilization.gpu,
                    "memory": utilization.memory
                }
            })
        
        nvml.nvmlShutdown()
        
        return {"gpus": gpus, "available": True}
        
    except Exception as e:
        return {"gpus": [], "available": False, "error": str(e)}
