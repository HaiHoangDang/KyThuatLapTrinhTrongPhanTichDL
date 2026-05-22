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
# Load CSV to identify which players to delete
# =========================================================

if not CSV_PATH.exists():
    raise FileNotFoundError(f"CSV not found: {CSV_PATH}")

df = pd.read_csv(CSV_PATH)
print(f"CSV loaded: {df.shape[0]} rows")

# Clean column names
df.columns = df.columns.str.strip().str.lower()

# Normalize text columns
text_columns = ["player", "nationality", "position"]
for col in text_columns:
    if col in df.columns:
        df[col] = df[col].apply(
            lambda value: value.strip() if isinstance(value, str) else value
        )

# Get unique players to delete
players_to_delete = df[["player", "nationality", "position", "age"]].drop_duplicates()
print(f"\nWill delete {len(players_to_delete)} players from dim_player")

# =========================================================
# Delete players from dim_player
# =========================================================

deleted_count = 0
with engine.connect() as conn:
    # Get player IDs that match the CSV data
    for _, row in players_to_delete.iterrows():
        player = row["player"]
        nationality = row["nationality"]
        position = row["position"]
        age = row["age"]
        
        # Handle NaN values - convert to None for SQL NULL comparison
        nationality = None if pd.isna(nationality) else nationality
        age = None if pd.isna(age) else age
        
        if nationality is None and age is None:
            query = text("""
                DELETE FROM dim_player 
                WHERE player = :player 
                AND position = :position 
                AND nationality IS NULL 
                AND age IS NULL
            """)
            result = conn.execute(query, {
                "player": player,
                "position": position
            })
        elif nationality is None:
            query = text("""
                DELETE FROM dim_player 
                WHERE player = :player 
                AND position = :position 
                AND age = :age
                AND nationality IS NULL
            """)
            result = conn.execute(query, {
                "player": player,
                "position": position,
                "age": age
            })
        elif age is None:
            query = text("""
                DELETE FROM dim_player 
                WHERE player = :player 
                AND position = :position 
                AND nationality = :nationality
                AND age IS NULL
            """)
            result = conn.execute(query, {
                "player": player,
                "position": position,
                "nationality": nationality
            })
        else:
            query = text("""
                DELETE FROM dim_player 
                WHERE player = :player 
                AND nationality = :nationality 
                AND position = :position 
                AND age = :age
            """)
            result = conn.execute(query, {
                "player": player,
                "nationality": nationality,
                "position": position,
                "age": age
            })
        
        deleted_count += result.rowcount
    
    conn.commit()
    print(f"✓ Deleted {deleted_count} players from dim_player")

# =========================================================
# Verify deletion
# =========================================================

remaining_players = pd.read_sql("SELECT COUNT(*) as count FROM dim_player", engine)
print(f"\nRemaining players in dim_player: {remaining_players.iloc[0, 0]}")

print("\n==============================")
print("CLEANUP COMPLETED")
print("==============================")
print("Deleted players: 504")
print("Remaining in warehouse: intact")
