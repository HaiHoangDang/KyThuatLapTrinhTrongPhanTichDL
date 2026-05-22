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
    / "player_features_standardization.csv"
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
# Helper functions
# =========================================================

def normalize_text_columns(dataframe: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Trim text columns. Keep null values unchanged."""
    dataframe = dataframe.copy()
    for col in columns:
        if col in dataframe.columns:
            dataframe[col] = dataframe[col].apply(
                lambda value: value.strip() if isinstance(value, str) else value
            )
    return dataframe


def normalize_age(dataframe: pd.DataFrame, column: str = "age") -> pd.DataFrame:
    """Convert age to nullable integer so 24 and 24.0 are treated as the same value."""
    dataframe = dataframe.copy()
    if column in dataframe.columns:
        dataframe[column] = pd.to_numeric(dataframe[column], errors="coerce").astype("Int64")
    return dataframe


def normalize_numeric_columns(dataframe: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Convert metric columns to numeric values when present."""
    dataframe = dataframe.copy()
    for col in columns:
        if col in dataframe.columns:
            dataframe[col] = pd.to_numeric(dataframe[col], errors="coerce")
    return dataframe


def key_series(dataframe: pd.DataFrame, columns: list[str]) -> pd.Series:
    """Create a null-safe composite key for comparing dataframe rows."""
    return dataframe[columns].astype("string").fillna("__NULL__").agg("||".join, axis=1)


def insert_missing(table_name: str, new_rows: pd.DataFrame, key_columns: list[str]) -> int:
    """
    Insert only rows whose key does not exist in the target table.

    This function does not require UNIQUE constraints in PostgreSQL.
    It prevents duplicate dimension/fact rows at ETL level.
    """
    new_rows = new_rows.copy()

    if new_rows.empty:
        print(f"{table_name}: no rows to insert")
        return 0

    new_rows = new_rows.drop_duplicates(subset=key_columns).reset_index(drop=True)

    existing_rows = pd.read_sql(
        f"SELECT {', '.join(key_columns)} FROM {table_name}",
        engine,
    )

    if not existing_rows.empty:
        existing_keys = set(key_series(existing_rows, key_columns))
        new_rows = new_rows[~key_series(new_rows, key_columns).isin(existing_keys)]

    if new_rows.empty:
        print(f"{table_name}: all rows already exist")
        return 0

    new_rows = new_rows.where(pd.notna(new_rows), None)
    new_rows.to_sql(table_name, engine, if_exists="append", index=False)

    print(f"{table_name}: inserted {len(new_rows)} rows")
    return len(new_rows)


def merge_null_safe(
    left: pd.DataFrame,
    right: pd.DataFrame,
    on: list[str],
    how: str = "left",
    suffixes: tuple[str, str] = ("", "_dim"),
) -> pd.DataFrame:
    """Merge dataframes using null-safe string keys."""
    left_temp = left.copy()
    right_temp = right.copy()

    left_key_cols = []
    right_key_cols = []

    for col in on:
        left_key = f"__left_key_{col}"
        right_key = f"__right_key_{col}"
        left_temp[left_key] = left_temp[col].astype("string").fillna("__NULL__")
        right_temp[right_key] = right_temp[col].astype("string").fillna("__NULL__")
        left_key_cols.append(left_key)
        right_key_cols.append(right_key)

    merged = left_temp.merge(
        right_temp,
        left_on=left_key_cols,
        right_on=right_key_cols,
        how=how,
        suffixes=suffixes,
    )

    drop_cols = left_key_cols + right_key_cols
    drop_cols += [col for col in merged.columns if col.endswith(suffixes[1])]
    merged = merged.drop(columns=drop_cols, errors="ignore")

    return merged


def update_existing_player_age(csv_players: pd.DataFrame) -> int:
    """
    SCD Type 1 behavior for dim_player.age.

    Player identity key must NOT include age.
    Key = player + nationality + position

    If the player already exists and CSV has a different age, update age.
    This prevents duplicate rows like:
      Bukayo Saka | England | Forward, Midfielder | 24
      Bukayo Saka | England | Forward, Midfielder | 25
    """
    rows = csv_players[["player", "nationality", "position", "age"]].drop_duplicates().copy()
    rows = rows.where(pd.notna(rows), None)

    updated = 0

    update_sql = text(
        """
        UPDATE dim_player
SET age = :age
WHERE player IS NOT DISTINCT FROM :player
  AND nationality IS NOT DISTINCT FROM :nationality
  AND position IS NOT DISTINCT FROM :position
  AND :age IS NOT NULL
  AND (
        age IS NULL
        OR :age > age
      )
        """
    )

    with engine.begin() as conn:
        for row in rows.to_dict(orient="records"):
            result = conn.execute(update_sql, row)
            updated += result.rowcount

    print(f"dim_player: updated age for {updated} existing rows")
    return updated


def get_canonical_player_dim() -> pd.DataFrame:
    """
    Read dim_player and return one canonical player_id per player identity.

    If dim_player already has duplicates from previous bad loads,
    this does not create more duplicates. It uses MIN(player_id) as the canonical ID.
    """
    player_dim = pd.read_sql(
        """
        SELECT player_id, player, nationality, position, age
        FROM dim_player
        """,
        engine,
    )

    player_dim = normalize_text_columns(player_dim, ["player", "nationality", "position"])
    player_dim = normalize_age(player_dim, "age")

    duplicate_check = (
        player_dim
        .groupby(["player", "nationality", "position"], dropna=False)
        .size()
        .reset_index(name="row_count")
    )

    duplicates = duplicate_check[duplicate_check["row_count"] > 1]
    if not duplicates.empty:
        print("\nWARNING: dim_player already contains duplicate natural keys.")
        print("The ETL will use MIN(player_id) as canonical player_id for fact loading.")
        print(duplicates.head(20))

    canonical = (
        player_dim
        .sort_values("player_id")
        .groupby(["player", "nationality", "position"], dropna=False, as_index=False)
        .agg(
            player_id=("player_id", "min"),
            age=("age", "first"),
        )
    )

    return canonical


def validate_fact_grain(fact_df: pd.DataFrame) -> None:
    """
    Validate fact table grain: one row per player + team + season.

    If the same player/team/season appears multiple times in CSV with different metrics,
    the script stops because that would be ambiguous.
    """
    grain = ["player_id", "team_id", "season_id"]

    duplicate_keys = (
        fact_df
        .groupby(grain, dropna=False)
        .size()
        .reset_index(name="row_count")
    )

    duplicate_keys = duplicate_keys[duplicate_keys["row_count"] > 1]

    if duplicate_keys.empty:
        return

    duplicated_rows = fact_df.merge(duplicate_keys[grain], on=grain, how="inner")

    # If duplicated rows are exactly identical, keeping one is safe.
    if len(duplicated_rows.drop_duplicates()) == len(duplicate_keys):
        return

    raise ValueError(
        "CSV contains multiple different fact rows for the same "
        "player_id + team_id + season_id. Please clean source CSV first.\n"
        f"{duplicated_rows.head(30)}"
    )


# =========================================================
# Load CSV
# =========================================================

if not CSV_PATH.exists():
    raise FileNotFoundError(f"CSV not found: {CSV_PATH}")

df = pd.read_csv(CSV_PATH, encoding="utf-8")
print("CSV loaded:", df.shape)

df.columns = df.columns.str.strip().str.lower()

rename_map = {
    "nation": "nationality",
    "pos": "position",
    "per_90_minutes_gls": "per90_gls",
    "per_90_minutes_ast": "per90_ast",
    "per_90_minutes_g_plus_a": "per90_g_plus_a",
}
df = df.rename(columns=rename_map)

text_columns = [
    "league", "league_name", "country",
    "player", "nationality", "position",
    "team", "season",
]

df = normalize_text_columns(df, text_columns)
df = normalize_age(df, "age")

# Remove exact duplicate source rows only.
df = df.drop_duplicates().reset_index(drop=True)

# Convert pandas NaN to None only after numeric cleanup.
df = df.where(pd.notna(df), None)

print("CSV rows after cleaning:", len(df))


# =========================================================
# Required columns validation
# =========================================================

required_columns = [
    "league", "league_name", "country",
    "player", "nationality", "position", "age",
    "team", "season",
    "market_value_eur", "market_value_log",
    "performance_gls", "performance_ast", "performance_g_plus_a",
    "performance_int", "performance_tklw",
    "per90_gls", "per90_ast", "per90_g_plus_a",
    "standard_sh", "standard_sot", "standard_sot_pct",
    "standard_g_per_sh", "standard_g_per_sot",
    "playing_time_mp", "playing_time_starts", "playing_time_min",
    "playing_time_min_pct", "playing_time_90s",
    "team_success_ppm", "team_success_on_minus_off",
    "goal_contribution", "goal_contribution_per90",
    "shot_efficiency", "defensive_contribution",
    "availability_ratio", "minutes_per_match",
]

missing_columns = [col for col in required_columns if col not in df.columns]
if missing_columns:
    raise ValueError(f"CSV is missing required columns: {missing_columns}")

required_not_null = ["player", "nationality", "position", "team", "league", "season"]
missing_required_values = df[df[required_not_null].isna().any(axis=1)]

if not missing_required_values.empty:
    raise ValueError(
        "CSV has null values in required identity columns:\n"
        f"{missing_required_values[required_not_null].head(30)}"
    )


# =========================================================
# Type cleanup for numeric columns
# =========================================================

integer_columns = [
    "performance_gls", "performance_ast", "performance_g_plus_a",
    "performance_int", "performance_tklw",
    "standard_sh", "standard_sot",
    "playing_time_mp", "playing_time_starts", "playing_time_min",
    "goal_contribution", "defensive_contribution",
    "market_value_eur",
]

decimal_columns = [
    "market_value_log",
    "per90_gls", "per90_ast", "per90_g_plus_a",
    "standard_sot_pct", "standard_g_per_sh", "standard_g_per_sot",
    "playing_time_min_pct", "playing_time_90s",
    "team_success_ppm", "team_success_on_minus_off",
    "goal_contribution_per90", "shot_efficiency",
    "availability_ratio", "minutes_per_match",
]

df = normalize_numeric_columns(df, integer_columns + decimal_columns)

for col in integer_columns:
    if col in df.columns:
        df[col] = df[col].round().astype("Int64")


# =========================================================
# 1. Incremental load dimensions
# =========================================================

# -------------------------
# dim_league
# -------------------------

dim_league = df[["league", "league_name", "country"]].drop_duplicates()
insert_missing(
    table_name="dim_league",
    new_rows=dim_league,
    key_columns=["league", "league_name", "country"],
)

# -------------------------
# dim_season
# -------------------------

dim_season = df[["season"]].drop_duplicates()
insert_missing(
    table_name="dim_season",
    new_rows=dim_season,
    key_columns=["season"],
)

# -------------------------
# dim_player
# IMPORTANT:
# Player identity does NOT include age.
# Age is an attribute that can change by season.
# -------------------------

csv_players = df[["player", "nationality", "position", "age"]].drop_duplicates().copy()

existing_player_keys = pd.read_sql(
    """
    SELECT player, nationality, position
    FROM dim_player
    """,
    engine,
)
existing_player_keys = normalize_text_columns(
    existing_player_keys,
    ["player", "nationality", "position"],
)

csv_player_keys = csv_players[["player", "nationality", "position"]].drop_duplicates().copy()

existing_keys = set(key_series(existing_player_keys, ["player", "nationality", "position"]))
csv_player_keys["__key"] = key_series(csv_player_keys, ["player", "nationality", "position"])

new_player_keys = csv_player_keys[
    ~csv_player_keys["__key"].isin(existing_keys)
].drop(columns=["__key"])

new_players = new_player_keys.merge(
    csv_players,
    on=["player", "nationality", "position"],
    how="left",
)

# If the same new player appears more than once in CSV with different age,
# use the latest/maximum age in the current CSV to avoid duplicate dim rows.
new_players = (
    new_players
    .groupby(["player", "nationality", "position"], dropna=False, as_index=False)
    .agg(age=("age", "max"))
)

if new_players.empty:
    print("dim_player: no new players to insert")
else:
    new_players = new_players.where(pd.notna(new_players), None)
    new_players.to_sql("dim_player", engine, if_exists="append", index=False)
    print(f"dim_player: inserted {len(new_players)} new players")

# Update age for existing players using SCD Type 1.
# For season 2024 load, this makes existing players reflect the 2024 age from CSV.
update_existing_player_age(csv_players)

# -------------------------
# dim_team
# -------------------------

league_dim = pd.read_sql(
    """
    SELECT league_id, league, league_name, country
    FROM dim_league
    """,
    engine,
)
league_dim = normalize_text_columns(league_dim, ["league", "league_name", "country"])

team_source = merge_null_safe(
    df[["team", "league", "league_name", "country"]].drop_duplicates(),
    league_dim,
    on=["league", "league_name", "country"],
)

if team_source["league_id"].isna().any():
    missing = team_source[
        team_source["league_id"].isna()
    ][["team", "league", "league_name", "country"]]
    raise ValueError(f"Cannot map league_id for these teams:\n{missing}")

dim_team = team_source[["team", "league_id"]].drop_duplicates()
insert_missing(
    table_name="dim_team",
    new_rows=dim_team,
    key_columns=["team", "league_id"],
)


# =========================================================
# 2. Reload dimensions after inserts/updates
# =========================================================

player_dim = get_canonical_player_dim()

league_dim = pd.read_sql(
    """
    SELECT league_id, league, league_name, country
    FROM dim_league
    """,
    engine,
)
league_dim = normalize_text_columns(league_dim, ["league", "league_name", "country"])

season_dim = pd.read_sql(
    """
    SELECT season_id, season
    FROM dim_season
    """,
    engine,
)
season_dim = normalize_text_columns(season_dim, ["season"])

team_dim = pd.read_sql(
    """
    SELECT team_id, team, league_id
    FROM dim_team
    """,
    engine,
)
team_dim = normalize_text_columns(team_dim, ["team"])


# =========================================================
# 3. Map dimension IDs into source rows
# =========================================================

load_df = merge_null_safe(
    df,
    player_dim[["player_id", "player", "nationality", "position"]],
    on=["player", "nationality", "position"],
)

load_df = merge_null_safe(
    load_df,
    league_dim,
    on=["league", "league_name", "country"],
)

load_df = merge_null_safe(
    load_df,
    season_dim,
    on=["season"],
)

load_df = merge_null_safe(
    load_df,
    team_dim,
    on=["team", "league_id"],
)

id_columns = ["player_id", "league_id", "season_id", "team_id"]
missing_ids = load_df[load_df[id_columns].isna().any(axis=1)]

if not missing_ids.empty:
    preview_cols = [
        "player", "nationality", "position", "age",
        "team", "league", "league_name", "country", "season",
        "player_id", "team_id", "league_id", "season_id",
    ]
    raise ValueError(
        "Some rows could not be mapped to warehouse IDs:\n"
        f"{missing_ids[preview_cols].head(30)}"
    )

for col in id_columns:
    load_df[col] = load_df[col].astype("int64")

print("Dimension IDs merged")


# =========================================================
# 4. Incremental load dim_market_value
# =========================================================

market_value_df = load_df[
    [
        "player_id",
        "season_id",
        "market_value_eur",
        "market_value_log",
    ]
].copy()

market_value_df = market_value_df.drop_duplicates(
    subset=["player_id", "season_id"],
    keep="last",
)

insert_missing(
    table_name="dim_market_value",
    new_rows=market_value_df,
    key_columns=["player_id", "season_id"],
)


# =========================================================
# 5. Incremental load fact_player_season
# =========================================================

fact_columns = [
    "player_id", "team_id", "league_id", "season_id",
    "performance_gls", "performance_ast", "performance_g_plus_a",
    "performance_int", "performance_tklw",
    "per90_gls", "per90_ast", "per90_g_plus_a",
    "standard_sh", "standard_sot", "standard_sot_pct",
    "standard_g_per_sh", "standard_g_per_sot",
    "playing_time_mp", "playing_time_starts", "playing_time_min",
    "playing_time_min_pct", "playing_time_90s",
    "team_success_ppm", "team_success_on_minus_off",
    "goal_contribution", "goal_contribution_per90",
    "shot_efficiency", "defensive_contribution",
    "availability_ratio", "minutes_per_match",
]

fact_df = load_df[fact_columns].copy()

# Validate that the CSV grain is correct.
# We keep all player-season/team-season metric rows.
# We only prevent duplicate load of the same player/team/season on rerun.
validate_fact_grain(fact_df)

fact_df = fact_df.drop_duplicates(
    subset=["player_id", "team_id", "season_id"],
    keep="last",
)

insert_missing(
    table_name="fact_player_season",
    new_rows=fact_df,
    key_columns=["player_id", "team_id", "season_id"],
)


# =========================================================
# Finish
# =========================================================

print("\n==============================")
print("INCREMENTAL CSV LOAD COMPLETED")
print("==============================")
print("CSV rows:", len(df))
print("Fact rows prepared:", len(fact_df))
print("Player dimension rows used:", len(player_dim))
print("League dimension rows:", len(league_dim))
print("Team dimension rows:", len(team_dim))
print("Season dimension rows:", len(season_dim))
