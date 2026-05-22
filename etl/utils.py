from __future__ import annotations

import io
import logging
import re
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "raw_data"
PROCESSED_DATA_DIR = PROJECT_ROOT / "processed_data"
CLEANED_DIR = PROCESSED_DATA_DIR / "cleaned"
LOGS_DIR = PROJECT_ROOT / "logs"

TEXT_COLUMNS = {"player", "player_name", "current_club", "position", "nationality", "team", "player_url", "preferred_foot", "joined_club", "previous_club"}


def ensure_directories() -> None:
    CLEANED_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


def setup_logger(name: str = "etl.clean") -> logging.Logger:
    ensure_directories()
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(LOGS_DIR / "clean.log", encoding="utf-8")
    file_handler.setFormatter(formatter)

    logger.addHandler(stream_handler)
    logger.addHandler(file_handler)
    return logger


def clean_column_names(df: pd.DataFrame) -> pd.DataFrame:
    output = df.copy()
    output.columns = [re.sub(r"\s+", " ", str(column).strip()) for column in output.columns]
    return output


def remove_empty_columns(df: pd.DataFrame) -> pd.DataFrame:
    output = df.copy()
    output = output.replace(r"^\s*$", np.nan, regex=True)
    return output.dropna(axis=1, how="all")


def normalize_player_name(value: object) -> str:
    if pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", str(value).strip())


def convert_numeric_columns(df: pd.DataFrame, exclude: Iterable[str] | None = None) -> pd.DataFrame:
    output = df.copy()
    excluded = TEXT_COLUMNS | set(exclude or [])

    for column in output.columns:
        if column in excluded:
            continue

        series = output[column]
        if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
            series = series.astype(str).str.strip().str.replace(",", "", regex=False).replace({"": np.nan})
            if column == "age":
                extracted_age = series.str.extract(r"\((\d+)\)", expand=False)
                series = extracted_age.fillna(series)

        output[column] = pd.to_numeric(series, errors="coerce")

    return output


def print_data_summary(name: str, df: pd.DataFrame) -> None:
    buffer = io.StringIO()
    df.info(buf=buffer)

    print(f"\n{'=' * 80}")
    print(f"Dataset: {name}")
    print(f"Shape: {df.shape}")
    print("\nInfo:")
    print(buffer.getvalue())
    print("Missing values:")
    print(df.isna().sum())
    print("\nHead:")
    print(df.head())
    print(f"{'=' * 80}\n")


def write_csv(df: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8")
