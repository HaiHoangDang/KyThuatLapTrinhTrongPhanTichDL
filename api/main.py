# api/main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config.settings import API_TITLE, API_VERSION, BASE_DIR
from api.routes.dw_routes import router as dw_router
from api.routes.analytics_routes import router as analytics_router
from api.routes.dashboard_routes import router as dashboard_router
app = FastAPI(
    title=API_TITLE,
    version=API_VERSION,
    description=(
        "Premier League Sports Analytics backend. "
        "Serves PostgreSQL Data Warehouse data, analytical CSV outputs, "
        "and multi-page dashboard templates."
    )
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "api" / "static")),
    name="static"
)

app.include_router(dashboard_router)
app.include_router(dw_router)
app.include_router(analytics_router)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "Premier League Sports Analytics API is running."
    }