"""
pipeline_merge.py
=================
Merge tất cả CSV từ Understat crawler → 1 file sạch duy nhất.

Chỉ giữ đúng những gì cần:
    ─ Identity / Mapping ─────────────────────────────────────────
    player          tên cầu thủ
    player_id       Understat ID  → join với FBref / Transfermarkt
    team            tên CLB
    team_id         Understat team ID
    league          tên giải
    season          mùa giải
    position        vị trí (GK / D / M / F)

    ─ Volume context (bắt buộc để tính per-90) ──────────────────
    matches         số trận ra sân
    minutes         tổng phút thi đấu

    ─ Core xG features (yêu cầu) ────────────────────────────────
    xg              Expected Goals
    xa              Expected Assists
    xg_chain        xG từ mọi action trong chuỗi tấn công
    xg_buildup      xG từ buildup (loại shot + key_pass)
    np_goals        Non-penalty Goals          (= npg)
    np_xg           Non-penalty xG             (= npxG)

    ─ Derived per-90 (tự tính) ──────────────────────────────────
    xg_p90 / xa_p90 / xg_chain_p90 / xg_buildup_p90
    np_goals_p90   / np_xg_p90

Loại bỏ hoàn toàn:
    goals, assists, shots, key_passes,
    yellow_cards, red_cards, own_goals,
    league_id, season_id          ← internal IDs không cần ra ngoài
    *_l2 columns                  ← cột tạm từ Layer 2
    *_l2dup columns               ← artifact của merge

Output:
    raw_data/understat/
        └── understat_final.csv   ← FILE DUY NHẤT sạch, sẵn dùng

Chạy:
    python pipeline_merge.py
    hoặc gọi run() từ code khác
"""

import logging
import sys
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────────────────────────────

RAW_DIR   = Path("raw_data/understat")
FINAL_OUT = RAW_DIR / "understat_final.csv"

# ── Chỉ giữ đúng những cột này (theo thứ tự hiển thị) ──────────
FINAL_COLS = [
    # Identity / Mapping
    "player",
    "player_id",
    "team",
    "team_id",
    "league",
    "season",
    "position",
    # Volume context
    "matches",
    "minutes",
    # Core xG features
    "xg",
    "xa",
    "xg_chain",
    "xg_buildup",
    "np_goals",
    "np_xg",
    # Per-90 normalized
    "xg_p90",
    "xa_p90",
    "xg_chain_p90",
    "xg_buildup_p90",
    "np_goals_p90",
    "np_xg_p90",
]

# ── Cột định danh để deduplicate ────────────────────────────────
DEDUP_KEYS = ["player_id", "team_id", "league", "season"]

# ── Min-minutes filter: loại cầu thủ quá ít phút ───────────────
MIN_MINUTES = 0   # đặt > 0 (vd: 90) nếu muốn filter

# ─────────────────────────────────────────────────────────────────
#  LOGGING
# ─────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────────────────────────

def _compute_per90(df: pd.DataFrame) -> pd.DataFrame:
    """
    Tính lại per-90 từ raw values (đề phòng chưa có hoặc bị sai
    sau khi outer-merge 2 layer).
    Công thức: value / (minutes / 90), clip minutes ≥ 1 tránh div/0.
    """
    if "minutes" not in df.columns:
        return df

    nineties = df["minutes"].clip(lower=1) / 90
    base_features = ["xg", "xa", "xg_chain", "xg_buildup", "np_goals", "np_xg"]

    for feat in base_features:
        if feat in df.columns:
            df[f"{feat}_p90"] = (df[feat] / nineties).round(4)

    return df


def _drop_unwanted_cols(df: pd.DataFrame) -> pd.DataFrame:
    """
    Xóa tất cả cột không nằm trong FINAL_COLS.
    Log danh sách cột bị loại để transparency.
    """
    dropped = [c for c in df.columns if c not in FINAL_COLS]
    if dropped:
        logger.info("  Loại bỏ %d cột không cần:", len(dropped))
        for col in dropped:
            logger.info("    ✗  %s", col)
    return df[[c for c in FINAL_COLS if c in df.columns]]


def _fill_layer2_gaps(df: pd.DataFrame) -> pd.DataFrame:
    """
    Sau outer-join, cầu thủ chỉ có ở Layer 2 sẽ thiếu np_goals / np_xg
    (Layer 2 không có 2 cột này). Điền 0.0 thay vì để NaN.
    """
    for col in ["np_goals", "np_xg"]:
        if col in df.columns:
            df[col] = df[col].fillna(0.0)
    return df


def _standardize_position(df: pd.DataFrame) -> pd.DataFrame:
    """
    Chuẩn hóa cột position về 4 nhóm: GK / D / M / F.
    Understat đôi khi trả về 'S' (substitute) hoặc chuỗi rỗng.
    """
    if "position" not in df.columns:
        return df

    pos_map = {
        "GK": "GK",
        "D" : "D",  "CB": "D", "LB": "D", "RB": "D", "WB": "D",
        "M" : "M",  "CM": "M", "DM": "M", "AM": "M", "LM": "M", "RM": "M",
        "F" : "F",  "CF": "F", "LW": "F", "RW": "F", "ST": "F",
        "S" : "F",  ""  : "Unknown",
    }
    df["position"] = (
        df["position"]
        .astype(str)
        .str.strip()
        .str.upper()
        .map(lambda p: pos_map.get(p, p))   # giữ nguyên nếu không map được
    )
    return df


# ─────────────────────────────────────────────────────────────────
#  LOAD & VALIDATE
# ─────────────────────────────────────────────────────────────────

def _load_csv(path: Path, label: str) -> pd.DataFrame | None:
    if not path.exists():
        logger.warning("  Không tìm thấy %s (%s) — bỏ qua.", label, path)
        return None
    df = pd.read_csv(path, encoding="utf-8-sig")
    logger.info("  Loaded %-25s → %d rows × %d cols", label, len(df), len(df.columns))
    return df


# ─────────────────────────────────────────────────────────────────
#  MAIN MERGE PIPELINE
# ─────────────────────────────────────────────────────────────────

def run(
    raw_dir: Path = RAW_DIR,
    output_path: Path = FINAL_OUT,
    min_minutes: int = MIN_MINUTES,
) -> pd.DataFrame:
    """
    Chạy toàn bộ pipeline merge:

        season_stats.csv  ──┐
                             ├─ OUTER JOIN → clean → understat_final.csv
        match_stats_agg.csv ─┘  (nếu có)

    Tham số:
        raw_dir      : thư mục chứa các CSV đã crawl
        output_path  : đường dẫn file output cuối cùng
        min_minutes  : filter cầu thủ ít hơn N phút (0 = không filter)

    Trả về:
        DataFrame sạch đã lưu vào output_path
    """

    logger.info("=" * 62)
    logger.info("  UNDERSTAT MERGE PIPELINE")
    logger.info("=" * 62)

    # ── 1. Load các file đầu vào ──────────────────────────────
    logger.info("\n[1/5] Load CSV files...")

    df_season = _load_csv(raw_dir / "season_stats.csv",     "season_stats.csv")
    df_match  = _load_csv(raw_dir / "match_stats_agg.csv",  "match_stats_agg.csv")

    if df_season is None and df_match is None:
        raise FileNotFoundError(
            f"Không có file nào để merge trong {raw_dir}.\n"
            "Hãy chạy understat_crawler.py trước."
        )

    # ── 2. Merge layer 1 + layer 2 (nếu có) ──────────────────
    logger.info("\n[2/5] Merge layers...")

    if df_season is not None and df_match is not None:
        # Xác định join keys chung
        join_keys = [k for k in ["player_id", "team_id", "league", "season"]
                     if k in df_season.columns and k in df_match.columns]

        # Bỏ cột identity/label trùng ở layer 2 (giữ từ layer 1)
        drop_from_l2 = [c for c in ["player", "team", "position", "matches", "minutes"]
                        if c in df_match.columns and c not in join_keys]
        df_match_slim = df_match.drop(columns=drop_from_l2, errors="ignore")

        df = pd.merge(
            df_season,
            df_match_slim,
            on=join_keys,
            how="outer",
            suffixes=("", "_l2"),
        )
        logger.info(
            "  Outer join: season(%d) + match_agg(%d) → merged(%d)",
            len(df_season), len(df_match), len(df),
        )

    elif df_season is not None:
        df = df_season.copy()
        logger.info("  Chỉ có Layer 1 → dùng season_stats trực tiếp (%d rows)", len(df))

    else:
        df = df_match.copy()
        logger.info("  Chỉ có Layer 2 → dùng match_stats_agg trực tiếp (%d rows)", len(df))

    # ── 3. Clean & Transform ──────────────────────────────────
    logger.info("\n[3/5] Clean & transform...")

    # 3a. Điền NaN ở np_goals / np_xg cho cầu thủ chỉ có Layer 2
    df = _fill_layer2_gaps(df)

    # 3b. Tính lại per-90 sạch (overwrite nếu đã có từ crawler)
    df = _compute_per90(df)

    # 3c. Chuẩn hóa position
    df = _standardize_position(df)

    # 3d. Filter min_minutes
    if min_minutes > 0 and "minutes" in df.columns:
        before = len(df)
        df = df[df["minutes"] >= min_minutes].copy()
        logger.info("  Filter minutes >= %d: %d → %d rows", min_minutes, before, len(df))

    # 3e. Deduplicate (cùng player_id + team + league + season)
    dedup_keys = [k for k in DEDUP_KEYS if k in df.columns]
    if dedup_keys:
        before = len(df)
        df = df.drop_duplicates(subset=dedup_keys, keep="first")
        if len(df) < before:
            logger.info("  Deduplicated: %d → %d rows (loại %d dups)", before, len(df), before - len(df))

    # ── 4. Chọn và sắp xếp cột cuối cùng ─────────────────────
    logger.info("\n[4/5] Select final columns...")

    df = _drop_unwanted_cols(df)

    missing_final = [c for c in FINAL_COLS if c not in df.columns]
    if missing_final:
        logger.warning("  Cột trong FINAL_COLS nhưng không có trong data: %s", missing_final)

    # ── 5. QC & Save ──────────────────────────────────────────
    logger.info("\n[5/5] Quality check & save...")

    # Null report
    null_report = df.isnull().mean() * 100
    has_null = null_report[null_report > 0]
    if has_null.empty:
        logger.info("  ✅  Không có null ở bất kỳ cột nào.")
    else:
        logger.info("  Null summary:")
        for col, pct in has_null.sort_values(ascending=False).items():
            flag = "⚠️ " if pct > 20 else "  "
            logger.info("  %s %-25s  %5.1f%% null", flag, col, pct)

    # Sắp xếp theo xg_chain giảm dần để dễ kiểm tra
    if "xg_chain" in df.columns:
        df = df.sort_values("xg_chain", ascending=False).reset_index(drop=True)

    # Lưu
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    # ── Summary ───────────────────────────────────────────────
    logger.info("\n" + "=" * 62)
    logger.info("  DONE")
    logger.info("  Output : %s", output_path.resolve())
    logger.info("  Shape  : %d rows × %d cols", len(df), len(df.columns))
    logger.info("=" * 62)

    # Preview top 10
    print("\n── Top 10 xGChain ──────────────────────────────────────────")
    preview = ["player", "team", "league", "matches", "minutes",
               "xg", "xa", "xg_chain", "xg_buildup", "np_goals", "np_xg"]
    preview = [c for c in preview if c in df.columns]
    print(df.head(10)[preview].to_string(index=False))

    # Schema cuối
    print("\n── Schema of understat_final.csv ───────────────────────────")
    print(f"  {'Column':<20} {'Dtype':<12} {'Non-null':>8}  {'Null%':>6}")
    print("  " + "─" * 52)
    for col in df.columns:
        dtype   = str(df[col].dtype)
        non_null = df[col].notna().sum()
        null_p  = df[col].isna().mean() * 100
        print(f"  {col:<20} {dtype:<12} {non_null:>8}  {null_p:>5.1f}%")

    return df


# ─────────────────────────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    run()