# api/routes/dashboard_routes.py

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from config.settings import BASE_DIR

templates = Jinja2Templates(
    directory=str(BASE_DIR / "api" / "templates")
)

router = APIRouter(tags=["Dashboard"])


@router.get("/", response_class=HTMLResponse)
def root(request: Request):
    return templates.TemplateResponse(
        request,
        "overview.html",
        {
            "active_page": "overview",
            "page_title": "Executive Overview"
        }
    )


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse(
        request,
        "overview.html",
        {
            "active_page": "overview",
            "page_title": "Executive Overview"
        }
    )


@router.get("/dashboard/market-value", response_class=HTMLResponse)
def market_value(request: Request):
    return templates.TemplateResponse(
        request,
        "market_value.html",
        {
            "active_page": "market_value",
            "page_title": "Market Value Analysis"
        }
    )


@router.get("/dashboard/correlation", response_class=HTMLResponse)
def correlation(request: Request):
    return templates.TemplateResponse(
        request,
        "correlation.html",
        {
            "active_page": "correlation",
            "page_title": "Correlation Analysis"
        }
    )


@router.get("/dashboard/position", response_class=HTMLResponse)
def position(request: Request):
    return templates.TemplateResponse(
        request,
        "position.html",
        {
            "active_page": "position",
            "page_title": "Position Analysis"
        }
    )


@router.get("/dashboard/cluster", response_class=HTMLResponse)
def cluster(request: Request):
    return templates.TemplateResponse(
        request,
        "cluster.html",
        {
            "active_page": "cluster",
            "page_title": "Player Cluster Analysis"
        }
    )


@router.get("/dashboard/players", response_class=HTMLResponse)
def players(request: Request):
    return templates.TemplateResponse(
        request,
        "players.html",
        {
            "active_page": "players",
            "page_title": "Player Explorer"
        }
    )


@router.get("/dashboard/scouting", response_class=HTMLResponse)
def scouting(request: Request):
    return templates.TemplateResponse(
        request,
        "scouting.html",
        {
            "active_page": "scouting",
            "page_title": "Scouting Insight"
        }
    )


@router.get("/dashboard/data-quality", response_class=HTMLResponse)
def data_quality(request: Request):
    return templates.TemplateResponse(
        request,
        "data_quality.html",
        {
            "active_page": "data_quality",
            "page_title": "Data Quality"
        }
    )

@router.get("/dashboard/player/{player_id}", response_class=HTMLResponse)
def player_detail(request: Request, player_id: int):
    return templates.TemplateResponse(
        request,
        "player_detail.html",
        {
            "active_page": "players",
            "page_title": "Player Detail",
            "player_id": player_id
        }
    )

    
