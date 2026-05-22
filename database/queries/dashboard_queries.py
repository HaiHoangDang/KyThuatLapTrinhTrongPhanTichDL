# database/queries/dashboard_queries.py

CLUSTER_LABEL_CASE = """
CASE pc.cluster_label
    WHEN 0 THEN 'Rotation Players'
    WHEN 1 THEN 'Elite Attackers'
    WHEN 2 THEN 'Defensive Players'
    WHEN 3 THEN 'Outliers'
    WHEN 4 THEN 'Creative Attackers'
    ELSE NULL
END
"""


BASE_PLAYER_QUERY = f"""
SELECT
    fps.fact_id,

    fps.player_id,
    dp.player,
    dp.nationality,
    dp.position,
    dp.age,

    fps.team_id,
    dt.team,

    fps.league_id,
    dl.league,
    dl.league_name,
    dl.country,

    fps.season_id,
    ds.season,

    fps.performance_gls,
    fps.performance_ast,
    fps.performance_g_plus_a,
    fps.goal_contribution,

    fps.per90_gls,
    fps.per90_ast,
    fps.per90_g_plus_a,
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

    pc.cluster_label AS cluster_id,
    {CLUSTER_LABEL_CASE} AS cluster_label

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

WHERE dmv.market_value_eur IS NOT NULL
  AND dmv.market_value_eur > 0
"""
