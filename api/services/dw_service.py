# api/services/dw_service.py

import pandas as pd

from database.database import engine
from database.queries.dashboard_queries import BASE_PLAYER_QUERY
from api.services.json_utils import dataframe_to_records


def get_players(
    season_id: int | None = None,
    season: str | None = None,
    player: str | None = None,
    team: str | None = None,
    position: str | None = None,
    cluster: int | None = None,
    limit: int = 500
):
    query = BASE_PLAYER_QUERY
    params = {}

    if season_id is not None:
        query += " AND fps.season_id = %(season_id)s"
        params["season_id"] = int(season_id)
    elif season:
        query += " AND ds.season = %(season)s"
        params["season"] = season

    if player:
        query += " AND dp.player ILIKE %(player)s"
        params["player"] = f"%{player}%"

    if team:
        query += " AND dt.team = %(team)s"
        params["team"] = team

    if position:
        query += " AND dp.position = %(position)s"
        params["position"] = position

    if cluster is not None:
        query += " AND pc.cluster_label = %(cluster)s"
        params["cluster"] = int(cluster)

    query += """
    ORDER BY dmv.market_value_eur DESC
    LIMIT %(limit)s;
    """
    params["limit"] = int(limit)

    df = pd.read_sql(query, engine, params=params)
    return dataframe_to_records(df)


def get_overview_kpis():
    query = """
    SELECT
        COUNT(*) AS total_player_seasons,
        COUNT(DISTINCT fps.player_id) AS unique_players,
        COUNT(DISTINCT fps.team_id) AS unique_teams,
        COUNT(DISTINCT fps.season_id) AS unique_seasons,
        AVG(dmv.market_value_eur) AS avg_market_value_eur,
        PERCENTILE_CONT(0.5) WITHIN GROUP (
            ORDER BY dmv.market_value_eur
        ) AS median_market_value_eur
    FROM fact_player_season fps
    LEFT JOIN dim_market_value dmv
        ON fps.player_id = dmv.player_id
       AND fps.season_id = dmv.season_id
    WHERE dmv.market_value_eur IS NOT NULL
      AND dmv.market_value_eur > 0;
    """

    df = pd.read_sql(query, engine)
    records = dataframe_to_records(df)
    return records[0] if records else {}


def get_market_value_by_position():
    query = """
    SELECT
        dp.position,
        COUNT(*) AS player_season_count,
        COUNT(DISTINCT fps.player_id) AS unique_players,
        AVG(dmv.market_value_eur) AS avg_market_value_eur,
        PERCENTILE_CONT(0.5) WITHIN GROUP (
            ORDER BY dmv.market_value_eur
        ) AS median_market_value_eur
    FROM fact_player_season fps
    LEFT JOIN dim_player dp
        ON fps.player_id = dp.player_id
    LEFT JOIN dim_market_value dmv
        ON fps.player_id = dmv.player_id
       AND fps.season_id = dmv.season_id
    WHERE dmv.market_value_eur IS NOT NULL
      AND dmv.market_value_eur > 0
      AND dp.position IS NOT NULL
    GROUP BY dp.position
    ORDER BY avg_market_value_eur DESC;
    """

    df = pd.read_sql(query, engine)
    return dataframe_to_records(df)


def get_market_value_by_cluster():
    query = """
    SELECT
        pc.cluster_label,
        COUNT(*) AS player_season_count,
        COUNT(DISTINCT fps.player_id) AS unique_players,
        AVG(dmv.market_value_eur) AS avg_market_value_eur,
        PERCENTILE_CONT(0.5) WITHIN GROUP (
            ORDER BY dmv.market_value_eur
        ) AS median_market_value_eur
    FROM fact_player_season fps
    LEFT JOIN dim_market_value dmv
        ON fps.player_id = dmv.player_id
       AND fps.season_id = dmv.season_id
    LEFT JOIN player_clusters pc
        ON fps.player_id = pc.player_id
       AND fps.team_id = pc.team_id
       AND fps.season_id = pc.season_id
    WHERE dmv.market_value_eur IS NOT NULL
      AND dmv.market_value_eur > 0
      AND pc.cluster_label IS NOT NULL
    GROUP BY pc.cluster_label
    ORDER BY avg_market_value_eur DESC;
    """

    df = pd.read_sql(query, engine)
    return dataframe_to_records(df)


def get_seasons():
    query = """
    SELECT season_id, season
    FROM dim_season
    ORDER BY season;
    """

    df = pd.read_sql(query, engine)
    return dataframe_to_records(df)


def get_teams():
    query = """
    SELECT team
    FROM dim_team
    ORDER BY team;
    """

    df = pd.read_sql(query, engine)
    return dataframe_to_records(df)


def get_positions():
    query = """
    SELECT DISTINCT position
    FROM dim_player
    WHERE position IS NOT NULL
    ORDER BY position;
    """

    df = pd.read_sql(query, engine)
    return dataframe_to_records(df)


def get_clusters():
    query = """
    SELECT DISTINCT cluster_label
    FROM player_clusters
    WHERE cluster_label IS NOT NULL
    ORDER BY cluster_label;
    """

    df = pd.read_sql(query, engine)
    return dataframe_to_records(df)


def get_undervalued_players(limit: int = 30):
    query = """
    WITH base AS (
        SELECT
            fps.fact_id,
            fps.player_id,
            dp.player,
            dt.team,
            ds.season,
            dp.position,
            dp.age,

            pc.cluster_label,

            dmv.market_value_eur AS actual_market_value,
            fps.goal_contribution_per90,
            fps.defensive_contribution,
            fps.playing_time_90s

        FROM fact_player_season fps

        LEFT JOIN dim_player dp
            ON fps.player_id = dp.player_id

        LEFT JOIN dim_team dt
            ON fps.team_id = dt.team_id

        LEFT JOIN dim_season ds
            ON fps.season_id = ds.season_id

        LEFT JOIN dim_market_value dmv
            ON fps.player_id = dmv.player_id
           AND fps.season_id = dmv.season_id

        LEFT JOIN player_clusters pc
            ON fps.player_id = pc.player_id
           AND fps.team_id = pc.team_id
           AND fps.season_id = pc.season_id

        WHERE dmv.market_value_eur IS NOT NULL
          AND dmv.market_value_eur > 0
          AND pc.cluster_label IS NOT NULL
          AND dp.position IS NOT NULL
    ),

    peer_median AS (
        SELECT
            position,
            cluster_label,
            PERCENTILE_CONT(0.5) WITHIN GROUP (
                ORDER BY actual_market_value
            ) AS expected_market_value
        FROM base
        GROUP BY position, cluster_label
    )

    SELECT
        b.fact_id,
        b.player_id,
        b.player,
        b.team,
        b.season,
        b.position,
        b.age,
        b.cluster_label,
        b.actual_market_value,
        pm.expected_market_value,
        b.actual_market_value - pm.expected_market_value AS market_value_gap,
        b.goal_contribution_per90,
        b.defensive_contribution,
        b.playing_time_90s

    FROM base b

    LEFT JOIN peer_median pm
        ON b.position = pm.position
       AND b.cluster_label = pm.cluster_label

    WHERE pm.expected_market_value IS NOT NULL
      AND b.actual_market_value < pm.expected_market_value

    ORDER BY market_value_gap ASC
    LIMIT %(limit)s;
    """

    df = pd.read_sql(query, engine, params={"limit": int(limit)})
    return dataframe_to_records(df)


def get_overvalued_players(limit: int = 30):
    query = """
    WITH base AS (
        SELECT
            fps.fact_id,
            fps.player_id,
            dp.player,
            dt.team,
            ds.season,
            dp.position,
            dp.age,

            pc.cluster_label,

            dmv.market_value_eur AS actual_market_value,
            fps.goal_contribution_per90,
            fps.defensive_contribution,
            fps.playing_time_90s

        FROM fact_player_season fps

        LEFT JOIN dim_player dp
            ON fps.player_id = dp.player_id

        LEFT JOIN dim_team dt
            ON fps.team_id = dt.team_id

        LEFT JOIN dim_season ds
            ON fps.season_id = ds.season_id

        LEFT JOIN dim_market_value dmv
            ON fps.player_id = dmv.player_id
           AND fps.season_id = dmv.season_id

        LEFT JOIN player_clusters pc
            ON fps.player_id = pc.player_id
           AND fps.team_id = pc.team_id
           AND fps.season_id = pc.season_id

        WHERE dmv.market_value_eur IS NOT NULL
          AND dmv.market_value_eur > 0
          AND pc.cluster_label IS NOT NULL
          AND dp.position IS NOT NULL
    ),

    peer_median AS (
        SELECT
            position,
            cluster_label,
            PERCENTILE_CONT(0.5) WITHIN GROUP (
                ORDER BY actual_market_value
            ) AS expected_market_value
        FROM base
        GROUP BY position, cluster_label
    )

    SELECT
        b.fact_id,
        b.player_id,
        b.player,
        b.team,
        b.season,
        b.position,
        b.age,
        b.cluster_label,
        b.actual_market_value,
        pm.expected_market_value,
        b.actual_market_value - pm.expected_market_value AS market_value_gap,
        b.goal_contribution_per90,
        b.defensive_contribution,
        b.playing_time_90s

    FROM base b

    LEFT JOIN peer_median pm
        ON b.position = pm.position
       AND b.cluster_label = pm.cluster_label

    WHERE pm.expected_market_value IS NOT NULL
      AND b.actual_market_value > pm.expected_market_value

    ORDER BY market_value_gap DESC
    LIMIT %(limit)s;
    """

    df = pd.read_sql(query, engine, params={"limit": int(limit)})
    return dataframe_to_records(df)

def get_player_detail(
    player_id: int,
    season_id: int | None = None,
    team_id: int | None = None,
    season: str | None = None,
):
    query = """
    SELECT
        fps.fact_id,
        fps.player_id,
        fps.team_id,
        fps.season_id,
        dp.player,
        dp.nationality,
        dp.position,
        dp.age,

        dt.team,
        dl.league,
        dl.league_name,
        dl.country,
        ds.season,

        fps.performance_gls,
        fps.performance_ast,
        fps.performance_g_plus_a,
        fps.goal_contribution,
        fps.goal_contribution_per90,

        fps.standard_sh,
        fps.standard_sot,
        fps.standard_sot_pct,
        fps.standard_g_per_sh,
        fps.standard_g_per_sot,
        fps.shot_efficiency,

        fps.performance_int,
        fps.performance_tklw,
        fps.defensive_contribution,

        fps.playing_time_mp,
        fps.playing_time_starts,
        fps.playing_time_min,
        fps.playing_time_min_pct,
        fps.playing_time_90s,
        fps.availability_ratio,
        fps.minutes_per_match,

        fps.team_success_ppm,
        fps.team_success_on_minus_off,

        dmv.market_value_eur,
        dmv.market_value_log,

        pc.cluster_label

    FROM fact_player_season fps

    LEFT JOIN dim_player dp
        ON fps.player_id = dp.player_id

    LEFT JOIN dim_team dt
        ON fps.team_id = dt.team_id

    LEFT JOIN dim_league dl
        ON fps.league_id = dl.league_id

    LEFT JOIN dim_season ds
        ON fps.season_id = ds.season_id

    LEFT JOIN dim_market_value dmv
        ON fps.player_id = dmv.player_id
       AND fps.season_id = dmv.season_id

    LEFT JOIN player_clusters pc
        ON fps.player_id = pc.player_id
       AND fps.team_id = pc.team_id
       AND fps.season_id = pc.season_id

    WHERE fps.player_id = %(player_id)s
      AND dmv.market_value_eur IS NOT NULL
      AND dmv.market_value_eur > 0
    """

    params = {"player_id": int(player_id)}

    if season_id is not None:
        query += " AND fps.season_id = %(season_id)s"
        params["season_id"] = int(season_id)
    elif season:
        query += " AND ds.season = %(season)s"
        params["season"] = season

    if team_id is not None:
        query += " AND fps.team_id = %(team_id)s"
        params["team_id"] = int(team_id)

    query += """
    ORDER BY ds.season DESC
    LIMIT 1;
    """

    df = pd.read_sql(query, engine, params=params)
    records = dataframe_to_records(df)

    return records[0] if records else {}


def get_player_seasons(player_id: int):
    query = """
    SELECT
        fps.fact_id,
        fps.player_id,
        fps.team_id,
        fps.season_id,
        dp.player,
        dp.nationality,
        dp.position,
        dp.age,

        dt.team,
        ds.season,

        fps.performance_gls,
        fps.performance_ast,
        fps.performance_g_plus_a,
        fps.goal_contribution,
        fps.goal_contribution_per90,

        fps.standard_sh,
        fps.standard_sot,
        fps.standard_sot_pct,
        fps.standard_g_per_sh,
        fps.standard_g_per_sot,
        fps.shot_efficiency,

        fps.performance_int,
        fps.performance_tklw,
        fps.defensive_contribution,

        fps.playing_time_mp,
        fps.playing_time_starts,
        fps.playing_time_min,
        fps.playing_time_min_pct,
        fps.playing_time_90s,
        fps.availability_ratio,
        fps.minutes_per_match,

        fps.team_success_ppm,
        fps.team_success_on_minus_off,

        dmv.market_value_eur,
        dmv.market_value_log,

        pc.cluster_label

    FROM fact_player_season fps

    LEFT JOIN dim_player dp
        ON fps.player_id = dp.player_id

    LEFT JOIN dim_team dt
        ON fps.team_id = dt.team_id

    LEFT JOIN dim_season ds
        ON fps.season_id = ds.season_id

    LEFT JOIN dim_market_value dmv
        ON fps.player_id = dmv.player_id
       AND fps.season_id = dmv.season_id

    LEFT JOIN player_clusters pc
        ON fps.player_id = pc.player_id
       AND fps.team_id = pc.team_id
       AND fps.season_id = pc.season_id

    WHERE fps.player_id = %(player_id)s
      AND dmv.market_value_eur IS NOT NULL
      AND dmv.market_value_eur > 0

    ORDER BY ds.season;
    """

    df = pd.read_sql(query, engine, params={"player_id": int(player_id)})
    return dataframe_to_records(df)

def get_player_profile_benchmark(
    player_id: int,
    season_id: int | None = None,
    team_id: int | None = None,
    season: str | None = None,
):
    """
    Build player radar profile using percentile ranking against players
    in the same position and same latest season.

    This is better than normalizing against the player's own history.
    """

    query = """
    WITH player_latest AS (
        SELECT
            fps.player_id,
            fps.team_id,
            dp.player,
            dp.position,
            ds.season_id,
            ds.season,
            pc.cluster_label,

            fps.goal_contribution_per90,
            fps.shot_efficiency,
            fps.defensive_contribution,
            fps.playing_time_90s,
            fps.team_success_ppm

        FROM fact_player_season fps

        LEFT JOIN dim_player dp
            ON fps.player_id = dp.player_id

        LEFT JOIN dim_season ds
            ON fps.season_id = ds.season_id

        LEFT JOIN player_clusters pc
            ON fps.player_id = pc.player_id
           AND fps.team_id = pc.team_id
           AND fps.season_id = pc.season_id

        WHERE fps.player_id = %(player_id)s
    """

    params = {"player_id": int(player_id)}

    if season_id is not None:
        query += " AND fps.season_id = %(season_id)s"
        params["season_id"] = int(season_id)
    elif season:
        query += " AND ds.season = %(season)s"
        params["season"] = season

    if team_id is not None:
        query += " AND fps.team_id = %(team_id)s"
        params["team_id"] = int(team_id)

    query += """
        ORDER BY ds.season DESC
        LIMIT 1
    ),

    peer_group AS (
        SELECT
            fps.player_id,
            fps.team_id,
            dp.player,
            dp.position,
            ds.season_id,
            ds.season,
            pc.cluster_label,

            fps.goal_contribution_per90,
            fps.shot_efficiency,
            fps.defensive_contribution,
            fps.playing_time_90s,
            fps.team_success_ppm

        FROM fact_player_season fps

        LEFT JOIN dim_player dp
            ON fps.player_id = dp.player_id

        LEFT JOIN dim_season ds
            ON fps.season_id = ds.season_id

        LEFT JOIN player_clusters pc
            ON fps.player_id = pc.player_id
           AND fps.team_id = pc.team_id
           AND fps.season_id = pc.season_id

        CROSS JOIN player_latest pl

        WHERE dp.position = pl.position
          AND ds.season_id = pl.season_id
    ),

    ranked AS (
        SELECT
            pg.*,

            PERCENT_RANK() OVER (
                ORDER BY pg.goal_contribution_per90
            ) AS attacking_percentile,

            PERCENT_RANK() OVER (
                ORDER BY pg.shot_efficiency
            ) AS shooting_percentile,

            PERCENT_RANK() OVER (
                ORDER BY pg.defensive_contribution
            ) AS defensive_percentile,

            PERCENT_RANK() OVER (
                ORDER BY pg.playing_time_90s
            ) AS playing_time_percentile,

            PERCENT_RANK() OVER (
                ORDER BY pg.team_success_ppm
            ) AS team_impact_percentile

        FROM peer_group pg
    )

    SELECT
        player_id,
        team_id,
        player,
        position,
        season,
        cluster_label,

        goal_contribution_per90,
        shot_efficiency,
        defensive_contribution,
        playing_time_90s,
        team_success_ppm,

        attacking_percentile,
        shooting_percentile,
        defensive_percentile,
        playing_time_percentile,
        team_impact_percentile

    FROM ranked

    WHERE player_id = (
        SELECT player_id
        FROM player_latest
    )
      AND team_id = (
        SELECT team_id
        FROM player_latest
    )
      AND season_id = (
        SELECT season_id
        FROM player_latest
    );
    """

    df = pd.read_sql(query, engine, params=params)
    records = dataframe_to_records(df)

    return records[0] if records else {}
