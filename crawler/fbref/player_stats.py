

"""
FBref Premier League Player Stats Crawler - FULL COVERAGE
==========================================================
Thu thap toan bo du lieu cau thu Premier League tu FBref.

Stat types duoc lay:
    - standard      : Goals, Assists, xG, Progressive passes/carries/runs
    - shooting      : Shots, SoT, xG, npxG, G/Sh
    - keeper        : GK stats (saves, PSxG, clean sheets, penalties)
    - playing_time  : Minutes played, starts, subs, 90s
    - misc          : Yellow/Red cards, fouls, aerials, PKs won/conceded

Cau truc output:
    raw_data/fbref/
        ├── player_standard_stats.csv
        ├── player_shooting_stats.csv
        ├── player_keeper_stats.csv
        ├── player_playing_time_stats.csv
        ├── player_misc_stats.csv
        ├── player_all_stats_merged.csv   ← MERGED toan bo (tru keeper)
        ├── keeper_full_stats.csv         ← GK stats rieng
        └── crawler.log

Cai dat:
    pip install soccerdata pandas

Chay:
    python player_stats.py
"""

import io
import logging
import sys
import warnings
from pathlib import Path

import pandas as pd
import soccerdata as sd

warnings.filterwarnings("ignore")


# ──────────────────────────────────────────────────────────────────────────────
# FIX UNICODE WINDOWS TERMINAL
# ──────────────────────────────────────────────────────────────────────────────

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


# ──────────────────────────────────────────────────────────────────────────────
# PATHS & CONFIG
# ──────────────────────────────────────────────────────────────────────────────

RAW_DIR = Path("raw_data/fbref")
RAW_DIR.mkdir(parents=True, exist_ok=True)

LEAGUE = "ENG-Premier League"
SEASON = "2024/2025"   # Mua truoc: 2024/25

# 5 stat types day du cua FBref
PLAYER_STAT_TYPES = [
    "standard",
    "shooting",
    "keeper",
    "playing_time",
    "misc",
]

# Cac stat de merge thanh bang tong hop (bo keeper vi la subset rieng)
MERGE_STAT_TYPES = ["standard", "shooting", "playing_time", "misc"]


# ──────────────────────────────────────────────────────────────────────────────
# LOGGING
# ──────────────────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(RAW_DIR / "crawler.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    FBref tra ve MultiIndex columns (group, stat).
    Ham nay flatten thanh 'group_stat' (lowercase, strip whitespace).
    Neu col chi co 1 level hoac level-0 bat dau bang 'Unnamed', giu nguyen ten level-1.
    """
    if not isinstance(df.columns, pd.MultiIndex):
        df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
        return df

    new_cols = []
    for top, sub in df.columns:
        top = str(top).strip()
        sub = str(sub).strip()

        if top.startswith("Unnamed") or top == "":
            new_cols.append(sub.lower().replace(" ", "_"))
        else:
            # Bo cac ky tu dac biet, lowercase
            col = f"{top}_{sub}".lower()
            col = col.replace(" ", "_").replace("/", "_per_").replace("%", "_pct")
            col = col.replace("+", "_plus_").replace("-", "_minus_").replace(".", "")
            col = col.strip("_")
            new_cols.append(col)

    df.columns = new_cols
    return df


def remove_duplicate_cols(df: pd.DataFrame) -> pd.DataFrame:
    """Xoa cac cot trung ten (giu cot dau tien)."""
    seen = {}
    keep = []
    for i, c in enumerate(df.columns):
        if c not in seen:
            seen[c] = i
            keep.append(c)
    return df[keep]


def safe_read_stat(fbref: sd.FBref, stat_type: str) -> pd.DataFrame | None:
    """Doc 1 stat type, tra ve DataFrame da flatten hoac None neu loi."""
    try:
        logger.info("  -> Crawling '%s'...", stat_type)
        df = fbref.read_player_season_stats(stat_type=stat_type)
        df = df.reset_index()
        df = flatten_columns(df)
        df = remove_duplicate_cols(df)
        logger.info("     OK: %d rows x %d cols", len(df), len(df.columns))
        return df
    except Exception as exc:
        logger.warning("     SKIP '%s': %s", stat_type, exc)
        return None


def merge_player_tables(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Merge cac bang theo keys: [league, season, team, player].
    Su dung outer join de giu toi da du lieu, tranh mat row.
    """
    # Index cols chung de join
    join_keys = ["league", "season", "team", "player"]

    # Cac meta cols xuat hien o nhieu bang - chi giu tu bang dau tien
    meta_cols = {"nation", "pos", "age", "born"}

    merged = None

    for stat_type in MERGE_STAT_TYPES:
        df = tables.get(stat_type)
        if df is None:
            continue

        # Dam bao join_keys ton tai
        missing_keys = [k for k in join_keys if k not in df.columns]
        if missing_keys:
            logger.warning(
                "  Bang '%s' thieu join keys: %s — bo qua merge",
                stat_type,
                missing_keys,
            )
            continue

        if merged is None:
            merged = df
            continue

        # Xac dinh cot se them vao (tranh trung meta cols)
        existing_non_key = set(merged.columns) - set(join_keys)
        new_cols = [
            c for c in df.columns
            if c not in join_keys and (
                c not in existing_non_key or c in meta_cols
            )
        ]
        df_to_merge = df[join_keys + [c for c in new_cols if c not in meta_cols]]

        merged = pd.merge(
            merged,
            df_to_merge,
            on=join_keys,
            how="outer",
            suffixes=("", f"_{stat_type}"),
        )

    return merged


# ──────────────────────────────────────────────────────────────────────────────
# MAIN CRAWLER
# ──────────────────────────────────────────────────────────────────────────────

def crawl_player_stats() -> dict[str, pd.DataFrame]:

    logger.info("=" * 65)
    logger.info("  FBREF PREMIER LEAGUE FULL CRAWLER")
    logger.info("  League : %s  |  Season : %s", LEAGUE, SEASON)
    logger.info("=" * 65)

    fbref = sd.FBref(leagues=LEAGUE, seasons=SEASON, no_cache=False)

    # ── 1. Thu thap tat ca stat types ────────────────────────────────────────
    logger.info("\n[1/3] Crawling player season stats...")
    tables: dict[str, pd.DataFrame] = {}

    for stat_type in PLAYER_STAT_TYPES:
        df = safe_read_stat(fbref, stat_type)
        if df is not None:
            tables[stat_type] = df

    if not tables:
        raise RuntimeError("Khong lay duoc du lieu nao tu FBref.")

    # ── 2. Luu CSV tung bang rieng ───────────────────────────────────────────
    logger.info("\n[2/3] Saving individual CSV files...")

    for stat_type, df in tables.items():
        out = RAW_DIR / f"player_{stat_type}_stats.csv"
        df.to_csv(out, index=False, encoding="utf-8-sig")
        logger.info("  Saved %-15s -> %s", stat_type, out.resolve())

    # ── 3. Merge toan bo (outfield players) ─────────────────────────────────
    logger.info("\n[3/3] Merging all non-keeper stats (outer join)...")

    merged = merge_player_tables(tables)

    if merged is not None:
        # Sap xep cot de de doc
        priority_cols = ["league", "season", "team", "player", "nation", "pos", "age", "born"]
        other_cols = [c for c in merged.columns if c not in priority_cols]
        final_order = [c for c in priority_cols if c in merged.columns] + sorted(other_cols)
        merged = merged[final_order]

        # Thong ke null
        null_pct = merged.isnull().mean().sort_values(ascending=False)
        high_null = null_pct[null_pct > 0.5]
        if not high_null.empty:
            logger.info(
                "  Canh bao: %d cot co >50%% null (thuong la GK columns trong outfield table):",
                len(high_null),
            )
            for col, pct in high_null.items():
                logger.info("    %-40s  %.1f%% null", col, pct * 100)

        out_merged = RAW_DIR / "player_all_stats_merged.csv"
        merged.to_csv(out_merged, index=False, encoding="utf-8-sig")
        logger.info(
            "\n  Merged table: %d rows x %d cols -> %s",
            len(merged),
            len(merged.columns),
            out_merged.resolve(),
        )
        tables["_merged"] = merged

    # ── Keeper rieng ─────────────────────────────────────────────────────────
    if "keeper" in tables:
        out_gk = RAW_DIR / "keeper_full_stats.csv"
        tables["keeper"].to_csv(out_gk, index=False, encoding="utf-8-sig")
        logger.info("  GK stats saved -> %s", out_gk.resolve())

    logger.info("\n" + "=" * 65)
    logger.info("  ALL DONE")
    logger.info("=" * 65)

    return tables


# ──────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":

    print("=" * 65)
    print("  PREMIER LEAGUE ANALYTICS — FULL DATA CRAWLER")
    print("=" * 65)

    tables = crawl_player_stats()

    print("\nSummary of downloaded tables:\n")
    print(f"  {'Table':<25} {'Rows':>6}  {'Cols':>5}  {'Null %':>7}")
    print("  " + "-" * 50)

    for name, df in tables.items():
        null_pct = df.isnull().mean().mean() * 100
        label = f"[merged]" if name == "_merged" else name
        print(f"  {label:<25} {len(df):>6}  {len(df.columns):>5}  {null_pct:>6.1f}%")

    print(f"\nOutput directory: {RAW_DIR.resolve()}")
    print("\nFiles created:")
    for f in sorted(RAW_DIR.glob("*.csv")):
        size_kb = f.stat().st_size / 1024
        print(f"  {f.name:<40} {size_kb:>8.1f} KB")
