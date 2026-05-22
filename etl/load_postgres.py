import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# =========================================================
# PostgreSQL Configuration
# =========================================================

DB_USER = "lab_user"
DB_PASSWORD = "Ltd@0309"
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "football_analytics"

PROJECT_ROOT = Path(__file__).resolve().parents[1]

CSV_PATH = (
    PROJECT_ROOT
    / "processed_data"
    / "features"
    / "player_features_2024_standardization.csv"
)

# =========================================================
# PostgreSQL Connection
# =========================================================

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME,
)

engine = create_engine(DATABASE_URL)

with engine.connect() as conn:
    conn.execute(text("SELECT 1"))

print("Connected to PostgreSQL")

# =========================================================
# DROP OLD TABLES
# =========================================================

drop_sql = """
DROP TABLE IF EXISTS fact_player_season CASCADE;
DROP TABLE IF EXISTS dim_market_value CASCADE;
DROP TABLE IF EXISTS dim_team CASCADE;
DROP TABLE IF EXISTS dim_player CASCADE;
DROP TABLE IF EXISTS dim_season CASCADE;
DROP TABLE IF EXISTS dim_league CASCADE;
"""

with engine.begin() as conn:
    conn.execute(text(drop_sql))

print("Old tables dropped")

# =========================================================
# CREATE TABLES
# =========================================================

schema_sql = """
CREATE TABLE dim_league (
    league_id SERIAL PRIMARY KEY,
    league TEXT NOT NULL,
    league_name TEXT,
    country TEXT
);

CREATE TABLE dim_player (
    player_id SERIAL PRIMARY KEY,
    player TEXT NOT NULL,
    nationality TEXT,
    position TEXT,
    age SMALLINT
);

CREATE TABLE dim_team (
    team_id SERIAL PRIMARY KEY,
    team TEXT NOT NULL,
    league_id INT REFERENCES dim_league(league_id)
);

CREATE TABLE dim_season (
    season_id SERIAL PRIMARY KEY,
    season TEXT NOT NULL UNIQUE
);

CREATE TABLE dim_market_value (
    player_id INT REFERENCES dim_player(player_id),
    season_id INT REFERENCES dim_season(season_id),
    market_value_eur BIGINT,
    market_value_log DOUBLE PRECISION,
    PRIMARY KEY (player_id, season_id)
);

CREATE TABLE fact_player_season (
    fact_id SERIAL PRIMARY KEY,

    player_id INT REFERENCES dim_player(player_id),
    team_id INT REFERENCES dim_team(team_id),
    league_id INT REFERENCES dim_league(league_id),
    season_id INT REFERENCES dim_season(season_id),

    performance_gls SMALLINT,
    performance_ast SMALLINT,
    performance_g_plus_a SMALLINT,
    performance_int SMALLINT,
    performance_tklw SMALLINT,

    per90_gls NUMERIC(5,2),
    per90_ast NUMERIC(5,2),
    per90_g_plus_a NUMERIC(5,2),

    standard_sh SMALLINT,
    standard_sot SMALLINT,
    standard_sot_pct NUMERIC(5,1),
    standard_g_per_sh NUMERIC(5,3),
    standard_g_per_sot NUMERIC(5,3),

    playing_time_mp SMALLINT,
    playing_time_starts SMALLINT,
    playing_time_min SMALLINT,
    playing_time_min_pct NUMERIC(5,1),
    playing_time_90s NUMERIC(6,2),

    team_success_ppm NUMERIC(4,2),
    team_success_on_minus_off NUMERIC(5,2),

    goal_contribution SMALLINT,
    goal_contribution_per90 NUMERIC(5,2),
    shot_efficiency NUMERIC(5,3),
    defensive_contribution SMALLINT,
    availability_ratio NUMERIC(5,3),
    minutes_per_match NUMERIC(6,1),

    UNIQUE (player_id, team_id, season_id)
);
"""

with engine.begin() as conn:
    conn.execute(text(schema_sql))

print("Tables created")

# =========================================================
# LOAD CSV
# =========================================================

if not CSV_PATH.exists():
    raise FileNotFoundError(f"CSV not found: {CSV_PATH}")

df = pd.read_csv(CSV_PATH)

print("CSV loaded:", df.shape)

# =========================================================
# CLEAN DATA
# =========================================================

df.columns = df.columns.str.strip().str.lower()

df = df.drop_duplicates()

# =========================================================
# INSERT dim_league
# =========================================================

dim_league = df[
    ["league", "league_name", "country"]
].drop_duplicates()

dim_league.to_sql(
    "dim_league",
    engine,
    if_exists="append",
    index=False
)

print("dim_league inserted")

# =========================================================
# INSERT dim_season
# =========================================================

dim_season = df[
    ["season"]
].drop_duplicates()

dim_season.to_sql(
    "dim_season",
    engine,
    if_exists="append",
    index=False
)

print("dim_season inserted")

# =========================================================
# INSERT dim_player
# =========================================================

dim_player = df[
    ["player", "nationality", "position", "age"]
].drop_duplicates()

dim_player.to_sql(
    "dim_player",
    engine,
    if_exists="append",
    index=False
)

print("dim_player inserted")

# =========================================================
# LOAD LEAGUE IDS
# =========================================================

league_dim = pd.read_sql(
    "SELECT * FROM dim_league",
    engine
)

# =========================================================
# CREATE dim_team
# =========================================================

dim_team = df[
    ["team", "league"]
].drop_duplicates()

dim_team = dim_team.merge(
    league_dim,
    on="league",
    how="left"
)

dim_team = dim_team[
    ["team", "league_id"]
].drop_duplicates()

dim_team.to_sql(
    "dim_team",
    engine,
    if_exists="append",
    index=False
)

print("dim_team inserted")

# =========================================================
# LOAD DIMENSIONS
# =========================================================

player_dim = pd.read_sql(
    "SELECT * FROM dim_player",
    engine
)

league_dim = pd.read_sql(
    "SELECT * FROM dim_league",
    engine
)

season_dim = pd.read_sql(
    "SELECT * FROM dim_season",
    engine
)

team_dim = pd.read_sql(
    "SELECT * FROM dim_team",
    engine
)

# =========================================================
# MERGE DIMENSION IDS
# =========================================================

df = df.merge(
    player_dim,
    on=["player", "nationality", "position", "age"],
    how="left"
)

df = df.merge(
    league_dim,
    on=["league", "league_name", "country"],
    how="left"
)

df = df.merge(
    season_dim,
    on="season",
    how="left"
)

df = df.merge(
    team_dim,
    on=["team", "league_id"],
    how="left"
)

print("Dimension IDs merged")

# =========================================================
# INSERT dim_market_value
# =========================================================

dim_market_value = df[
    [
        "player_id",
        "season_id",
        "market_value_eur",
        "market_value_log"
    ]
].drop_duplicates()

dim_market_value.to_sql(
    "dim_market_value",
    engine,
    if_exists="append",
    index=False
)

print("dim_market_value inserted")

# =========================================================
# CREATE FACT TABLE
# =========================================================

fact_df = df[
    [
        "player_id",
        "team_id",
        "league_id",
        "season_id",

        "performance_gls",
        "performance_ast",
        "performance_g_plus_a",
        "performance_int",
        "performance_tklw",

        "per_90_minutes_gls",
        "per_90_minutes_ast",
        "per_90_minutes_g_plus_a",

        "standard_sh",
        "standard_sot",
        "standard_sot_pct",
        "standard_g_per_sh",
        "standard_g_per_sot",

        "playing_time_mp",
        "playing_time_starts",
        "playing_time_min",
        "playing_time_min_pct",
        "playing_time_90s",

        "team_success_ppm",
        "team_success_on_minus_off",

        "goal_contribution",
        "goal_contribution_per90",
        "shot_efficiency",
        "defensive_contribution",
        "availability_ratio",
        "minutes_per_match"
    ]
]

# =========================================================
# RENAME FACT COLUMNS
# =========================================================

fact_df = fact_df.rename(
    columns={
        "per_90_minutes_gls": "per90_gls",
        "per_90_minutes_ast": "per90_ast",
        "per_90_minutes_g_plus_a": "per90_g_plus_a"
    }
)

# =========================================================
# REMOVE DUPLICATES
# =========================================================

fact_df = fact_df.drop_duplicates()

# =========================================================
# INSERT FACT TABLE
# =========================================================

fact_df.to_sql(
    "fact_player_season",
    engine,
    if_exists="append",
    index=False
)

print("fact_player_season inserted")

# =========================================================
# FINISH
# =========================================================

print("\n==============================")
print("DATA WAREHOUSE LOAD COMPLETED")
print("==============================")

print("Fact table shape:", fact_df.shape)
print("Players:", len(player_dim))
print("Teams:", len(team_dim))
print("Leagues:", len(league_dim))
print("Seasons:", len(season_dim))