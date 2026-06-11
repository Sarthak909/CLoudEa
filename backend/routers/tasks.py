import asyncio
import platform
import psutil
from fastapi import APIRouter

router = APIRouter()


@router.get("/hardware")
async def hardware_info():
    cpu_pct = await asyncio.to_thread(psutil.cpu_percent, 0.5)

    return {
        "os": platform.system(),
        "os_version": platform.version(),
        "cpu_count": psutil.cpu_count(),
        "cpu_percent": cpu_pct,
        "ram_total_gb": round(psutil.virtual_memory().total / 1e9, 1),
        "ram_available_gb": round(psutil.virtual_memory().available / 1e9, 1),
        "disk_free_gb": round(psutil.disk_usage("/").free / 1e9, 1),
    }
