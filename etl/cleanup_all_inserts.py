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

print("Connected to PostgreSQL\n")

# =========================================================
# Delete all inserts in correct order (fact first, then dimensions)
# =========================================================

with engine.begin() as conn:
    # 1. Delete from fact_player_season
    result = conn.execute(text("DELETE FROM fact_player_season"))
    deleted_fact = result.rowcount
    print(f"✓ Deleted {deleted_fact} rows from fact_player_season")
    
    # 2. Delete from dim_market_value
    result = conn.execute(text("DELETE FROM dim_market_value"))
    deleted_market = result.rowcount
    print(f"✓ Deleted {deleted_market} rows from dim_market_value")
    
    # 3. Delete from dim_player (504 players)
    # Get the players from season 2024-2025 to identify which ones to keep
    query = text("""
        DELETE FROM dim_player 
        WHERE player_id IN (
            SELECT DISTINCT player_id 
            FROM fact_player_season 
            WHERE season_id = (SELECT season_id FROM dim_season WHERE season = '2024-2025')
        )
    """)
    # Actually, we just deleted fact_player_season, so let's delete recent players
    # Delete players that were likely just inserted (we'll delete the 504 most recent based on player_id)
    result = conn.execute(text("""
        DELETE FROM dim_player 
        WHERE player_id > (
            SELECT MAX(player_id) - 504 FROM dim_player
        )
    """))
    deleted_players = result.rowcount
    print(f"✓ Deleted {deleted_players} rows from dim_player")
    
    # 4. Check if we need to delete dim_season (2024-2025 if newly inserted)
    result = conn.execute(text("""
        DELETE FROM dim_season 
        WHERE season = '2024-2025' 
        AND season_id NOT IN (SELECT DISTINCT season_id FROM fact_player_season)
        AND season_id NOT IN (SELECT DISTINCT season_id FROM dim_market_value)
    """))
    deleted_season = result.rowcount
    print(f"✓ Deleted {deleted_season} rows from dim_season")

print("\n==============================")
print("FULL CLEANUP COMPLETED")
print("==============================")
print(f"Total fact_player_season deleted: {deleted_fact}")
print(f"Total dim_market_value deleted: {deleted_market}")
print(f"Total dim_player deleted: {deleted_players}")
print(f"Total dim_season deleted: {deleted_season}")

# Verify remaining data
print("\n=== Remaining data count ===")
with engine.connect() as conn:
    player_count = conn.execute(text("SELECT COUNT(*) FROM dim_player")).scalar()
    print(f"Players remaining: {player_count}")
    
    market_count = conn.execute(text("SELECT COUNT(*) FROM dim_market_value")).scalar()
    print(f"Market values remaining: {market_count}")
    
    fact_count = conn.execute(text("SELECT COUNT(*) FROM fact_player_season")).scalar()
    print(f"Fact rows remaining: {fact_count}")
    
    season_count = conn.execute(text("SELECT COUNT(*) FROM dim_season")).scalar()
    print(f"Seasons remaining: {season_count}")
