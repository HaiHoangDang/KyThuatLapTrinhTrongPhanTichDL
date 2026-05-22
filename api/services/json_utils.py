# api/services/json_utils.py

from decimal import Decimal
import math
import numpy as np
import pandas as pd


def make_json_safe(value):
    if value is None:
        return None

    if isinstance(value, Decimal):
        value = float(value)

    if isinstance(value, np.integer):
        return int(value)

    if isinstance(value, np.floating):
        value = float(value)

    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return value

    try:
        if pd.isna(value):
            return None
    except TypeError:
        pass

    if isinstance(value, np.bool_):
        return bool(value)

    return value


def dataframe_to_records(df: pd.DataFrame):
    df = df.replace([np.inf, -np.inf], np.nan)
    df = df.astype(object).where(pd.notnull(df), None)

    records = df.to_dict(orient="records")

    safe_records = []
    for row in records:
        safe_records.append({
            key: make_json_safe(value)
            for key, value in row.items()
        })

    return safe_records