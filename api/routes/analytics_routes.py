# api/routes/analytics_routes.py

from fastapi import APIRouter

from api.services import analytics_service

router = APIRouter(
    prefix="/api/analytics",
    tags=["Analytical CSV Outputs"]
)


@router.get("/market-value-correlation")
def market_value_correlation():
    return analytics_service.read_analytics_csv("overall_market_value_correlation.csv")


@router.get("/feature-groups")
def feature_groups():
    return analytics_service.read_analytics_csv("feature_group_correlation_summary.csv")


@router.get("/raw-vs-partial-correlation")
def raw_vs_partial_correlation():
    return analytics_service.read_analytics_csv("raw_vs_partial_correlation.csv")


@router.get("/position-summary")
def position_summary():
    return analytics_service.get_position_summary()


@router.get("/top-features-by-position")
def top_features_by_position():
    return analytics_service.get_top_features_by_position()


@router.get("/cluster-summary")
def cluster_summary():
    return analytics_service.get_cluster_summary()


@router.get("/top-features-by-cluster")
def top_features_by_cluster():
    return analytics_service.get_top_features_by_cluster()


@router.get("/cluster-position-distribution")
def cluster_position_distribution():
    return analytics_service.get_cluster_position_distribution()
