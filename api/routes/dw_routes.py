# api/routes/dw_routes.py

from fastapi import APIRouter, Query

from api.services import dw_service

router = APIRouter(
    prefix="/api/dw",
    tags=["Data Warehouse"]
)


@router.get("/overview-kpis")
def overview_kpis():
    return dw_service.get_overview_kpis()


@router.get("/players")
def players(
    season_id: int | None = Query(None),
    season: str | None = Query(None),
    player: str | None = Query(None),
    team: str | None = Query(None),
    position: str | None = Query(None),
    cluster: int | None = Query(None),
    limit: int = Query(500, ge=1, le=2000)
):
    return dw_service.get_players(
        season_id=season_id,
        season=season,
        player=player,
        team=team,
        position=position,
        cluster=cluster,
        limit=limit
    )


@router.get("/market-value-by-position")
def market_value_by_position():
    return dw_service.get_market_value_by_position()


@router.get("/market-value-by-cluster")
def market_value_by_cluster():
    return dw_service.get_market_value_by_cluster()


@router.get("/seasons")
def seasons():
    return dw_service.get_seasons()


@router.get("/teams")
def teams():
    return dw_service.get_teams()


@router.get("/positions")
def positions():
    return dw_service.get_positions()


@router.get("/clusters")
def clusters():
    return dw_service.get_clusters()


@router.get("/scouting/undervalued")
def undervalued_players(
    limit: int = Query(30, ge=1, le=200)
):
    return dw_service.get_undervalued_players(limit=limit)


@router.get("/scouting/overvalued")
def overvalued_players(
    limit: int = Query(30, ge=1, le=200)
):
    return dw_service.get_overvalued_players(limit=limit)

@router.get("/player/{player_id}")
def player_detail(
    player_id: int,
    season_id: int | None = Query(None),
    team_id: int | None = Query(None),
    season: str | None = Query(None),
):
    return dw_service.get_player_detail(
        player_id,
        season_id=season_id,
        team_id=team_id,
        season=season,
    )


@router.get("/player/{player_id}/seasons")
def player_seasons(player_id: int):
    return dw_service.get_player_seasons(player_id)

@router.get("/player/{player_id}/profile-benchmark")
def player_profile_benchmark(
    player_id: int,
    season_id: int | None = Query(None),
    team_id: int | None = Query(None),
    season: str | None = Query(None),
):
    return dw_service.get_player_profile_benchmark(
        player_id,
        season_id=season_id,
        team_id=team_id,
        season=season,
    )
