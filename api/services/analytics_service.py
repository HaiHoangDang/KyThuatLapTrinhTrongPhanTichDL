# api/services/analytics_service.py

import pandas as pd
from sqlalchemy.exc import SQLAlchemyError

from config.settings import ANALYTICS_OUTPUT_DIR
from database.database import engine
from api.services.json_utils import dataframe_to_records


CLUSTER_NAMES = {
    0: "Rotation / Limited Minutes Players",
    1: "High Attacking Output Players",
    2: "Defensive Regular Starters",
}

CLUSTER_LABEL_BY_NAME = {name: label for label, name in CLUSTER_NAMES.items()}


def read_analytics_csv(filename: str):
    file_path = ANALYTICS_OUTPUT_DIR / filename

    if not file_path.exists():
        return {
            "error": f"File not found: {str(file_path)}"
        }

    df = pd.read_csv(file_path)
    return dataframe_to_records(df)


def _feature_group_from_name(feature: str | None) -> str:
    feature_name = str(feature or "").lower()

    if any(token in feature_name for token in ["gls", "ast", "g_plus_a", "goal"]):
        return "attacking"
    if any(token in feature_name for token in ["sh", "sot", "shot"]):
        return "shooting"
    if any(token in feature_name for token in ["defensive", "tkl", "int"]):
        return "defensive"
    if any(token in feature_name for token in ["playing_time", "minutes", "starts", "90s"]):
        return "playing_time"
    if "team_success" in feature_name:
        return "team_context"

    return "other"


def get_position_summary():
    file_path = ANALYTICS_OUTPUT_DIR / "position_summary.csv"

    if not file_path.exists():
        return []

    df = pd.read_csv(file_path)
    return dataframe_to_records(df)


def get_top_features_by_position():
    file_path = ANALYTICS_OUTPUT_DIR / "top_features_by_position.csv"

    if not file_path.exists():
        return []

    df = pd.read_csv(file_path)

    if df.empty:
        return []

    if "feature" not in df.columns:
        return []

    if "position" not in df.columns and "group" in df.columns:
        df["position"] = df["group"]

    if "position" not in df.columns:
        df["position"] = None

    if "correlation" not in df.columns:
        for source_column in [
            "pearson_corr",
            "correlation_with_market_value_log",
            "pearson",
        ]:
            if source_column in df.columns:
                df["correlation"] = df[source_column]
                break

    if "abs_correlation" not in df.columns:
        for source_column in ["abs_corr", "abs_correlation", "abs_pearson", "abs_spearman"]:
            if source_column in df.columns:
                df["abs_correlation"] = df[source_column]
                break

    if "feature_group" not in df.columns:
        df["feature_group"] = df["feature"].apply(_feature_group_from_name)

    if "correlation" not in df.columns:
        df["correlation"] = None
    else:
        df["correlation"] = pd.to_numeric(df["correlation"], errors="coerce")

    if "abs_correlation" not in df.columns:
        df["abs_correlation"] = df["correlation"].abs()
    else:
        df["abs_correlation"] = pd.to_numeric(df["abs_correlation"], errors="coerce")

    return dataframe_to_records(df)


def _table_columns(table_name: str) -> set[str]:
    query = """
    SELECT column_name
    FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = %(table_name)s;
    """

    try:
        df = pd.read_sql(query, engine, params={"table_name": table_name})
    except SQLAlchemyError:
        return set()

    return set(df["column_name"].tolist())


def _has_required_columns(table_name: str, required_columns: set[str]) -> bool:
    return required_columns.issubset(_table_columns(table_name))


def _cluster_name_sql(alias: str = "pc") -> str:
    return f"""
    CASE {alias}.cluster_label
        WHEN 0 THEN '{CLUSTER_NAMES[0]}'
        WHEN 1 THEN '{CLUSTER_NAMES[1]}'
        WHEN 2 THEN '{CLUSTER_NAMES[2]}'
        ELSE CONCAT('Cluster ', {alias}.cluster_label)
    END
    """


def _normalize_cluster_label(row: pd.Series):
    raw_label = row.get("cluster_label")
    if pd.notna(raw_label):
        try:
            return int(raw_label)
        except (TypeError, ValueError):
            pass

    group = row.get("group")
    if pd.notna(group):
        return CLUSTER_LABEL_BY_NAME.get(str(group))

    cluster_name = row.get("cluster_name")
    if pd.notna(cluster_name):
        return CLUSTER_LABEL_BY_NAME.get(str(cluster_name))

    return None


def get_top_features_by_cluster():
    file_path = ANALYTICS_OUTPUT_DIR / "top_features_by_cluster.csv"

    if not file_path.exists():
        return []

    df = pd.read_csv(file_path)

    if df.empty:
        return []

    df["cluster_label"] = df.apply(_normalize_cluster_label, axis=1)
    df["cluster_name"] = df.apply(
        lambda row: row.get("cluster_name")
        if pd.notna(row.get("cluster_name"))
        else row.get("group")
        if pd.notna(row.get("group"))
        else CLUSTER_NAMES.get(row.get("cluster_label")),
        axis=1,
    )

    if "correlation" not in df.columns:
        for source_column in [
            "pearson_corr",
            "pearson",
            "correlation_with_market_value_log",
            "raw_corr",
        ]:
            if source_column in df.columns:
                df["correlation"] = df[source_column]
                break

    if "abs_correlation" not in df.columns:
        for source_column in ["abs_corr", "abs_correlation", "abs_pearson", "abs_spearman"]:
            if source_column in df.columns:
                df["abs_correlation"] = df[source_column]
                break

    if "sample_size" in df.columns and "n" not in df.columns:
        df["n"] = df["sample_size"]

    if "correlation" not in df.columns:
        df["correlation"] = None

    if "abs_correlation" not in df.columns:
        df["abs_correlation"] = df["correlation"].abs()

    df = df[df["cluster_label"].isin(CLUSTER_NAMES.keys())]

    return dataframe_to_records(df)


def get_cluster_summary():
    if not _has_required_columns("player_clusters", {"player_id", "team_id", "season_id", "cluster_label"}):
        return []

    required_fact_columns = {
        "player_id",
        "team_id",
        "season_id",
        "per90_gls",
        "per90_ast",
        "per90_g_plus_a",
        "standard_sh",
        "standard_sot_pct",
        "standard_g_per_sh",
        "performance_int",
        "performance_tklw",
        "playing_time_90s",
        "minutes_per_match",
        "availability_ratio",
        "goal_contribution_per90",
        "shot_efficiency",
        "defensive_contribution",
    }

    if not _has_required_columns("fact_player_season", required_fact_columns):
        return []

    if not _has_required_columns("dim_player", {"player_id", "age"}):
        return []

    if not _has_required_columns("dim_market_value", {"player_id", "season_id", "market_value_eur", "market_value_log"}):
        return []

    query = f"""
    SELECT
        pc.cluster_label,
        {_cluster_name_sql("pc")} AS cluster_name,
        COUNT(*) AS player_season_count,
        AVG(dmv.market_value_eur) AS avg_market_value_eur,
        AVG(dmv.market_value_log) AS avg_market_value_log,
        AVG(dp.age) AS avg_age,
        AVG(fps.per90_gls) AS avg_per90_gls,
        AVG(fps.per90_ast) AS avg_per90_ast,
        AVG(fps.per90_g_plus_a) AS avg_per90_g_plus_a,
        AVG(fps.standard_sh) AS avg_standard_sh,
        AVG(fps.standard_sot_pct) AS avg_standard_sot_pct,
        AVG(fps.standard_g_per_sh) AS avg_standard_g_per_sh,
        AVG(fps.performance_int) AS avg_performance_int,
        AVG(fps.performance_tklw) AS avg_performance_tklw,
        AVG(fps.playing_time_90s) AS avg_playing_time_90s,
        AVG(fps.minutes_per_match) AS avg_minutes_per_match,
        AVG(fps.availability_ratio) AS avg_availability_ratio,
        AVG(fps.goal_contribution_per90) AS avg_goal_contribution_per90,
        AVG(fps.shot_efficiency) AS avg_shot_efficiency,
        AVG(fps.defensive_contribution) AS avg_defensive_contribution
    FROM player_clusters pc
    JOIN fact_player_season fps
        ON pc.player_id = fps.player_id
       AND pc.team_id = fps.team_id
       AND pc.season_id = fps.season_id
    JOIN dim_player dp
        ON fps.player_id = dp.player_id
    LEFT JOIN dim_market_value dmv
        ON fps.player_id = dmv.player_id
       AND fps.season_id = dmv.season_id
    WHERE pc.cluster_label IN (0, 1, 2)
    GROUP BY pc.cluster_label
    ORDER BY pc.cluster_label;
    """

    try:
        df = pd.read_sql(query, engine)
    except SQLAlchemyError:
        return []

    return dataframe_to_records(df)


def get_cluster_position_distribution():
    if not _has_required_columns("player_clusters", {"player_id", "team_id", "season_id", "cluster_label"}):
        return []

    if not _has_required_columns("fact_player_season", {"player_id", "team_id", "season_id"}):
        return []

    if not _has_required_columns("dim_player", {"player_id", "position"}):
        return []

    query = f"""
    WITH counts AS (
        SELECT
            pc.cluster_label,
            {_cluster_name_sql("pc")} AS cluster_name,
            COALESCE(dp.position, 'Unknown') AS position,
            COUNT(*) AS player_season_count
        FROM player_clusters pc
        JOIN fact_player_season fps
            ON pc.player_id = fps.player_id
           AND pc.team_id = fps.team_id
           AND pc.season_id = fps.season_id
        JOIN dim_player dp
            ON fps.player_id = dp.player_id
        WHERE pc.cluster_label IN (0, 1, 2)
        GROUP BY pc.cluster_label, dp.position
    )
    SELECT
        cluster_label,
        cluster_name,
        position,
        player_season_count,
        player_season_count::float
            / NULLIF(SUM(player_season_count) OVER (PARTITION BY cluster_label), 0)
            AS cluster_position_pct
    FROM counts
    ORDER BY cluster_label, position;
    """

    try:
        df = pd.read_sql(query, engine)
    except SQLAlchemyError:
        return []

    return dataframe_to_records(df)
