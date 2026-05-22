"""
crawl_understats.py
===================
Crawl du lieu cau thu Premier League tu Understat (soccerdata).

Fix:
    - SEASON = "2025" (nam bat dau mua 2025/26, Understat dung nam bat dau)
    - no_cache=False de dung cache khi co the, giam risk bi block
    - Debug ro rang khi playersData rong
    - Toan bo ASCII trong log, khong co Unicode de tranh cp1252 loi

Output:
    raw_data/understat/
        season_stats_raw.csv     <- raw chua filter
        understat_final.csv      <- file sach duy nhat
        crawler.log
"""

import io
import json
import logging
import sys
import time
import warnings
from pathlib import Path

import pandas as pd
import soccerdata as sd

warnings.filterwarnings("ignore")

# -----------------------------------------------------------------
#  FIX UNICODE WINDOWS - phai dat TRUOC logging.basicConfig
# -----------------------------------------------------------------

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(
        sys.stdout.buffer, encoding="utf-8", errors="replace"
    )
    sys.stderr = io.TextIOWrapper(
        sys.stderr.buffer, encoding="utf-8", errors="replace"
    )

# -----------------------------------------------------------------
#  CONFIG
# -----------------------------------------------------------------

RAW_DIR = Path("raw_data/understat")
RAW_DIR.mkdir(parents=True, exist_ok=True)

LEAGUE = "ENG-Premier League"

# QUAN TRONG: Understat dung NAM BAT DAU mua
# Mua 2025/26 -> truyen "2025"  (KHONG PHAI "2026")
# Mua 2024/25 -> truyen "2024"
SEASON = "2025"

# Whitelist cot giu lai trong file final
FINAL_COLS = [
    "player",
    "player_id",
    "team",
    "team_id",
    "league",
    "season",
    "position",
    "matches",
    "minutes",
    "xg",
    "xa",
    "xg_chain",
    "xg_buildup",
    "np_goals",
    "np_xg",
    # per-90 se duoc tinh va them vao
    "xg_p90",
    "xa_p90",
    "xg_chain_p90",
    "xg_buildup_p90",
    "np_goals_p90",
    "np_xg_p90",
]

# -----------------------------------------------------------------
#  LOGGING
# -----------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(RAW_DIR / "crawler.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


# -----------------------------------------------------------------
#  HELPERS
# -----------------------------------------------------------------

def fix_multiindex(df: pd.DataFrame) -> pd.DataFrame:
    """
    soccerdata tra ve DataFrame voi set_index(['league','season','team','player']).
    -> .columns chi chua cac stat cols, index chua identity cols.
    -> reset_index() de flat hoa.

    Neu df rong (stats=[]), soccerdata tra ve pd.DataFrame(index=index_list)
    -> index la RangeIndex rong, .columns rong -> shape (0,0) hoac (N,0).
    """
    # Truong hop binh thuong: MultiIndex
    if isinstance(df.index, pd.MultiIndex):
        return df.reset_index()

    # Truong hop df rong: index la list cac ten cot
    # soccerdata: return pd.DataFrame(index=index) voi index=["league","season","team","player"]
    # -> df.index = Index(['league','season','team','player'], dtype='object')
    # -> df.shape  = (4, 0)   <- 4 rows chinh la 4 ten cot, 0 cols thuc su
    if df.shape[1] == 0 and df.shape[0] > 0:
        logger.warning(
            "DataFrame returned with shape %s and 0 columns. "
            "This means playersData was empty on Understat.",
            df.shape
        )
        logger.warning("Index values (these are column names, not rows): %s", list(df.index))
        return pd.DataFrame()  # tra ve rong thuc su

    # Truong hop RangeIndex binh thuong (da flat)
    return df.reset_index() if df.index.name is not None else df


def add_per90(df: pd.DataFrame) -> pd.DataFrame:
    nineties = df["minutes"].clip(lower=1) / 90
    for feat in ["xg", "xa", "xg_chain", "xg_buildup", "np_goals", "np_xg"]:
        if feat in df.columns:
            df[f"{feat}_p90"] = (df[feat] / nineties).round(4)
    return df


def keep_final_cols(df: pd.DataFrame) -> pd.DataFrame:
    available = [c for c in FINAL_COLS if c in df.columns]
    dropped   = [c for c in df.columns if c not in available]
    if dropped:
        logger.info("Dropping %d cols: %s", len(dropped), dropped)
    return df[available].copy()


# -----------------------------------------------------------------
#  CRAWL
# -----------------------------------------------------------------

def crawl() -> pd.DataFrame | None:
    logger.info("=" * 55)
    logger.info("Understat Crawler - EPL Season 2025/26")
    logger.info("League : %s", LEAGUE)
    logger.info("Season : %s  (Understat format: start year)", SEASON)
    logger.info("=" * 55)

    # no_cache=False: dung cache neu co, giam request, tranh rate-limit
    # force_cache se duoc thu neu lan dau fail
    understat = sd.Understat(
        leagues=LEAGUE,
        seasons=SEASON,
        no_cache=False,
    )

    # --- Debug: kiem tra read_seasons co tra ve dung khong ---
    logger.info("Step 1/4 - Checking available seasons...")
    try:
        df_seasons = understat.read_seasons()
        logger.info("Available seasons:")
        logger.info("%s", df_seasons.to_string())
    except Exception as exc:
        logger.error("read_seasons() failed: %s", exc)
        return None

    # --- Fetch player stats ---
    logger.info("Step 2/4 - Fetching player season stats...")
    try:
        df_raw = understat.read_player_season_stats()
    except Exception as exc:
        logger.error("read_player_season_stats() failed: %s", exc)
        return None

    logger.info("Raw return - type: %s", type(df_raw).__name__)
    logger.info("Raw return - index type: %s", type(df_raw.index).__name__)
    logger.info("Raw return - index names: %s", list(df_raw.index.names))
    logger.info("Raw return - shape: %s", df_raw.shape)
    logger.info("Raw return - columns: %s", list(df_raw.columns))

    # --- Fix MultiIndex / empty ---
    logger.info("Step 3/4 - Flattening index...")
    df = fix_multiindex(df_raw)

    if df is None or df.empty:
        logger.error(
            "No player data found. Possible causes:\n"
            "  1. SEASON='%s' is wrong. Understat uses START year of season.\n"
            "     2025/26 -> '2025', 2024/25 -> '2024'\n"
            "  2. The season has not started yet and Understat has no data.\n"
            "  3. Network issue / rate-limit when fetching live data.\n"
            "  Try: set no_cache=True OR try SEASON='2024' for last season.",
            SEASON
        )
        return None

    logger.info("After flatten - shape: %d rows x %d cols", len(df), len(df.columns))
    logger.info("Columns: %s", list(df.columns))

    return df


# -----------------------------------------------------------------
#  PIPELINE
# -----------------------------------------------------------------

def run_pipeline() -> pd.DataFrame | None:
    t0 = time.time()

    # 1. Crawl
    df = crawl()
    if df is None:
        return None

    # 2. Save raw (truoc khi drop cot)
    raw_path = RAW_DIR / "season_stats_raw.csv"
    df.to_csv(raw_path, index=False, encoding="utf-8-sig")
    logger.info("Saved raw: %s (%d rows x %d cols)", raw_path, len(df), len(df.columns))

    # 3. Filter minutes > 0
    if "minutes" in df.columns:
        before = len(df)
        df = df[df["minutes"] > 0].copy()
        logger.info("Filter minutes>0: %d -> %d rows", before, len(df))

    # 4. Per-90
    logger.info("Step 4/4 - Computing per-90 and cleaning...")
    if "minutes" in df.columns:
        df = add_per90(df)

    # 5. Chi giu cot can thiet
    df = keep_final_cols(df)

    # 6. Deduplicate
    dedup_keys = [k for k in ["player_id", "league", "season"] if k in df.columns]
    if dedup_keys:
        before = len(df)
        df = df.drop_duplicates(subset=dedup_keys).reset_index(drop=True)
        if len(df) < before:
            logger.info("Dedup: %d -> %d", before, len(df))

    # 7. Sort by xg_chain desc
    if "xg_chain" in df.columns:
        df = df.sort_values("xg_chain", ascending=False).reset_index(drop=True)

    # 8. Null QC
    null_pct = df.isnull().mean() * 100
    bad = null_pct[null_pct > 0]
    if bad.empty:
        logger.info("QC: No nulls.")
    else:
        for col, pct in bad.items():
            logger.info("QC null - %-20s %.1f%%", col, pct)

    # 9. Save final
    final_path = RAW_DIR / "understat_final.csv"
    df.to_csv(final_path, index=False, encoding="utf-8-sig")

    elapsed = time.time() - t0
    logger.info("=" * 55)
    logger.info("DONE in %.1fs", elapsed)
    logger.info("Rows   : %d", len(df))
    logger.info("Cols   : %d -> %s", len(df.columns), list(df.columns))
    logger.info("Output : %s", final_path.resolve())
    logger.info("=" * 55)

    return df


# -----------------------------------------------------------------
#  ENTRY POINT
# -----------------------------------------------------------------

if __name__ == "__main__":

    df_result = run_pipeline()

    if df_result is not None and not df_result.empty:
        print()
        print("=" * 55)
        print(" DONE - understat_final.csv")
        print("=" * 55)

        preview_cols = [c for c in
            ["player", "team", "position", "matches", "minutes",
             "xg", "xa", "xg_chain", "xg_buildup", "np_goals", "np_xg"]
            if c in df_result.columns]

        print(f"\nTop 10 by xg_chain ({len(df_result)} total players):\n")
        print(df_result.head(10)[preview_cols].to_string(index=False))

        print("\nSchema:")
        print(f"  {'Column':<22} {'Dtype':<12} {'Null%':>6}")
        print("  " + "-" * 44)
        for col in df_result.columns:
            null_p = df_result[col].isna().mean() * 100
            print(f"  {col:<22} {str(df_result[col].dtype):<12} {null_p:>5.1f}%")

        print(f"\nFile: {(RAW_DIR / 'understat_final.csv').resolve()}")

    else:
        print()
        print("=" * 55)
        print(" FAILED - No data saved.")
        print("=" * 55)
        print()
        print("Troubleshooting:")
        print("  1. Check SEASON value:")
        print("     SEASON = '2025'  -> mua 2025/26  (dang chay)")
        print("     SEASON = '2024'  -> mua 2024/25  (da ket thuc, co du lieu)")
        print()
        print("  2. Thu doi SEASON = '2024' de test truoc.")
        print()
        print("  3. Neu van loi, xem log tai:")
        print(f"     {(RAW_DIR / 'crawler.log').resolve()}")