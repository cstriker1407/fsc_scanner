from contextlib import asynccontextmanager
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from database import init_db, close_db
from routers import projects, versions, artifacts, code_scans, firmware_scans, rulesets, tool_presets

executor = ThreadPoolExecutor(max_workers=4)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    app.state.executor = executor
    yield
    await close_db()
    executor.shutdown(wait=False)


app = FastAPI(
    title="FSC Scanner",
    description="Firmware & Source Code Security Scanner for ISO/SAE 21434",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(projects.router, prefix="/api/projects", tags=["Projects"])
app.include_router(versions.router, prefix="/api", tags=["Versions"])
app.include_router(artifacts.router, prefix="/api", tags=["Artifacts"])
app.include_router(code_scans.router, prefix="/api/code-scans", tags=["Code Scans"])
app.include_router(firmware_scans.router, prefix="/api/firmware-scans", tags=["Firmware Scans"])
app.include_router(rulesets.router, prefix="/api/rulesets", tags=["MISRA Rulesets"])
app.include_router(tool_presets.router, prefix="/api/tool-presets", tags=["Tool Presets"])

STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(STATIC_DIR / "assets")), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa_fallback(full_path: str):
        if full_path.startswith("api/"):
            from fastapi import HTTPException
            raise HTTPException(status_code=404)
        index = STATIC_DIR / "index.html"
        return FileResponse(str(index))
