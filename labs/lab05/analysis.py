import math
import re
from datetime import datetime

import numpy as np
import pandas as pd
from scipy.stats import pearsonr

VALID_GROUPS = {"group-1", "group-2", "group-3", "group-4"}
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RAW_COLUMNS = [
    "source_file",
    "card_index",
    "record_id",
    "observed_at",
    "group",
    "x",
    "y",
]


def _is_valid_date(value: str) -> bool:
    if not DATE_PATTERN.match(value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return False
    return True


def _parse_non_negative_float(value: str) -> float | None:
    cleaned = value.strip().replace(",", ".")
    try:
        num = float(cleaned)
    except ValueError:
        return None
    if not math.isfinite(num) or num < 0:
        return None
    return num


def clean_records(
    raw_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """Очищує первинну таблицю, повертає (clean_df, rejected_df, quality_metrics)."""
    valid_rows: list[dict[str, object]] = []
    rejected_rows: list[dict[str, object]] = []

    for row in raw_df.to_dict(orient="records"):
        record_id = str(row.get("record_id", "")).strip()
        observed_at = str(row.get("observed_at", "")).strip()
        group = str(row.get("group", "")).strip()
        raw_x = str(row.get("x", "")).strip()
        raw_y = str(row.get("y", "")).strip()

        reason = ""
        x_val: float | None = None
        y_val: float = np.nan

        if not record_id:
            reason = "empty record_id"
        elif not _is_valid_date(observed_at):
            reason = "invalid observed_at date"
        elif group not in VALID_GROUPS:
            reason = "invalid group"
        else:
            x_val = _parse_non_negative_float(raw_x)
            if x_val is None:
                reason = "invalid x value"
            elif raw_y not in {"", "-", "—"}:
                parsed_y = _parse_non_negative_float(raw_y)
                if parsed_y is None:
                    reason = "invalid y value"
                else:
                    y_val = parsed_y

        if reason:
            rejected_entry = {col: row.get(col, "") for col in RAW_COLUMNS}
            rejected_entry["reason"] = reason
            rejected_rows.append(rejected_entry)
        else:
            valid_rows.append(
                {
                    "source_file": row["source_file"],
                    "card_index": int(row["card_index"]),
                    "record_id": record_id,
                    "observed_at": observed_at,
                    "group": group,
                    "x": x_val,
                    "y": y_val,
                }
            )

    rejected_df = pd.DataFrame(rejected_rows, columns=[*RAW_COLUMNS, "reason"])
    valid_df = pd.DataFrame(valid_rows, columns=RAW_COLUMNS)

    before_dedup = len(valid_df)
    clean_df = valid_df.drop_duplicates(subset=["record_id"], keep="first").reset_index(
        drop=True
    )
    clean_df["x"] = pd.to_numeric(clean_df["x"], errors="coerce")
    clean_df["y"] = pd.to_numeric(clean_df["y"], errors="coerce")

    raw_count = len(raw_df)
    rejected_count = len(rejected_df)
    duplicate_count = before_dedup - len(clean_df)
    clean_count = len(clean_df)
    missing_y_count = int(clean_df["y"].isna().sum())

    if raw_count != rejected_count + duplicate_count + clean_count:
        raise ValueError("Порушено баланс кількості рядків після очищення")

    quality = {
        "raw_count": raw_count,
        "rejected_count": rejected_count,
        "duplicate_count": duplicate_count,
        "clean_count": clean_count,
        "missing_y_count": missing_y_count,
    }
    return clean_df, rejected_df, quality


def build_group_summary(clean_df: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """Формує групове зведення за ознакою group."""
    summary_rows: list[dict[str, object]] = []
    for group_name, grp in clean_df.groupby("group", sort=True):
        rows_count = len(grp)
        known_series = grp["y"].dropna()
        known_y = int(known_series.count())
        missing_y = rows_count - known_y

        if known_y > 0:
            mean_y: float = float(known_series.mean())
            median_y: float = float(known_series.median())
            above_count = int((known_series >= threshold).sum())
        else:
            mean_y = np.nan
            median_y = np.nan
            above_count = 0

        summary_rows.append(
            {
                "group": group_name,
                "rows": rows_count,
                "known_y": known_y,
                "missing_y": missing_y,
                "mean_y": mean_y,
                "median_y": median_y,
                "above_count": above_count,
            }
        )

    columns = [
        "group",
        "rows",
        "known_y",
        "missing_y",
        "mean_y",
        "median_y",
        "above_count",
    ]
    return pd.DataFrame(summary_rows, columns=columns)


def compute_numpy_summary(clean_df: pd.DataFrame) -> dict[str, float | None]:
    """Обчислює середнє та стандартне відхилення (ddof=0) для всіх відомих y."""
    known_y = clean_df["y"].dropna().to_numpy(dtype=float)
    if known_y.size == 0:
        return {"mean_y": None, "std_y": None}

    mean_val = float(np.mean(known_y))
    std_val = float(np.std(known_y, ddof=0))
    if not (math.isfinite(mean_val) and math.isfinite(std_val)):
        raise ValueError("Отримано нескінченне або NaN значення у NumPy-статистиці")

    return {"mean_y": mean_val, "std_y": std_val}


def _compute_single_correlation(
    df: pd.DataFrame,
) -> dict[str, int | float | str | None]:
    valid_pairs = df[df["x"].notna() & df["y"].notna()]
    pairs_count = len(valid_pairs)

    if pairs_count < 3:
        return {"pairs": pairs_count, "r": None, "status": "insufficient_data"}

    x_arr = valid_pairs["x"].to_numpy(dtype=float)
    y_arr = valid_pairs["y"].to_numpy(dtype=float)

    if np.ptp(x_arr) == 0.0 or np.ptp(y_arr) == 0.0:
        return {"pairs": pairs_count, "r": None, "status": "constant_input"}

    result = pearsonr(x_arr, y_arr)
    r_value = float(result.statistic)
    if not math.isfinite(r_value):
        raise ValueError("Коефіцієнт кореляції Пірсона не є скінченним числом")

    return {"pairs": pairs_count, "r": r_value, "status": "ok"}


def compute_correlations(clean_df: pd.DataFrame) -> dict[str, object]:
    """Обчислює кореляцію Пірсона загалом і окремо для кожної групи."""
    overall = _compute_single_correlation(clean_df)
    by_group: dict[str, dict[str, int | float | str | None]] = {}

    for group_name, grp in clean_df.groupby("group", sort=True):
        by_group[str(group_name)] = _compute_single_correlation(grp)

    return {"overall": overall, "by_group": by_group}


def run_analysis(
    raw_df: pd.DataFrame,
    variant: int,
    threshold: float,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """Запускає повний цикл очищення та аналізу."""
    clean_df, rejected_df, quality = clean_records(raw_df)
    group_summary_df = build_group_summary(clean_df, threshold)
    numpy_summary = compute_numpy_summary(clean_df)
    correlation = compute_correlations(clean_df)

    summary = {
        "variant": variant,
        "threshold": threshold,
        "quality": quality,
        "numpy_summary": numpy_summary,
        "correlation": correlation,
    }
    return clean_df, rejected_df, group_summary_df, summary
