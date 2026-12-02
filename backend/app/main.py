import asyncio
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.clock import SystemClock
from app.db import SessionLocal, init_db
from app.demo import demo_mode_enabled, seed_demo_data
from app.profiles import sweep_pending_profiles
from app.routers.auth import router as auth_router
from app.routers.check_ins import router as check_ins_router
from app.routers.demo import router as demo_router
from app.routers.finances import router as finances_router
from app.routers.notifications import router as notifications_router
from app.routers.payments import router as payments_router
from app.routers.profiles import router as profiles_router
from app.routers.sessions import router as sessions_router
from app.routers.team import router as team_router

FRONTEND_DIST = "frontend_dist"
SWEEP_INTERVAL = timedelta(hours=1)


def _sweep_once() -> None:
    db = SessionLocal()
    try:
        sweep_pending_profiles(db, clock=SystemClock())
    finally:
        db.close()


def _seed_demo_once() -> None:
    db = SessionLocal()
    try:
        seed_demo_data(db, clock=SystemClock())
    finally:
        db.close()


async def _sweep_hourly() -> None:
    while True:
        await asyncio.sleep(SWEEP_INTERVAL.total_seconds())
        _sweep_once()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    if demo_mode_enabled():
        _seed_demo_once()
    _sweep_once()
    task = asyncio.create_task(_sweep_hourly())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="Volleyball Club API", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(profiles_router)
app.include_router(sessions_router)
app.include_router(check_ins_router)
app.include_router(payments_router)
app.include_router(demo_router)
app.include_router(finances_router)
app.include_router(notifications_router)
app.include_router(team_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# The built frontend is copied here in the container image; the directory is
# absent in local dev, so mounting it is skipped outside the image.
if os.path.isdir(FRONTEND_DIST):

    @app.get("/confirm", include_in_schema=False)
    def confirm_page() -> FileResponse:
        """The confirmation email's link; StaticFiles only serves index.html at the root."""
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))

    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
