"""Small helpers shared by the data-processing scripts."""
import pandas as pd

VALUE_COLS = [
    "Immigracions_homes", "Immigracions_dones", "Immigracions_total",
    "Emigracions_homes", "Emigracions_dones", "Emigracions_total",
    "Saldo_migratori_homes", "Saldo_migratori_dones", "Saldo_migratori_total",
]


def drop_repeated_tail(df: pd.DataFrame, year_col="Any", group_col="Grup_edat"):
    """Remove years whose migration table is an exact copy of the previous year.

    IDESCAT returns the latest available table when a year that does not exist yet
    is requested, so the last 'years' of a download can be repeated copies of the
    last real one. From the first year that equals the previous one, that year and
    all later years are dropped.

    Returns (clean_df, dropped_years).
    """
    wide = {y: g.set_index(group_col)[VALUE_COLS].sort_index()
            for y, g in df.groupby(year_col)}
    years = sorted(wide)
    cut = None
    for prev, cur in zip(years, years[1:]):
        if wide[prev].equals(wide[cur]):
            cut = cur
            break
    if cut is None:
        return df.copy(), []
    return df[df[year_col] < cut].copy(), [y for y in years if y >= cut]
