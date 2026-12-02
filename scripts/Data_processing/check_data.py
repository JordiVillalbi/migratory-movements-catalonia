"""Sanity checks on the raw and processed demography data used in the paper.

Exit code 1 if any check fails. Run:  python scripts/Data_processing/check_data.py
"""
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Image_creation"))
from figures_paper import AGE_MAP_EN, LAST_FLOW_YEAR, LAST_POP_YEAR  # noqa: E402
from idescat_utils import drop_repeated_tail

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "demografia"
PROC = ROOT / "data" / "processed" / "demografia" / "estudi_impacte_migracions.csv"
GROUPS = list(AGE_MAP_EN)
errors = []


def check(ok, msg):
    print(("OK    " if ok else "FAIL  ") + msg)
    if not ok:
        errors.append(msg)


def group_of(label):
    n = 100 if label.startswith("100") else int(re.search(r"\d+", label).group())
    return 0 if n < 15 else 1 if n < 30 else 2 if n < 35 else 3 if n < 45 else 4 if n < 60 else 5


raw = pd.read_csv(RAW / "poblacio_raw_idescat.csv", sep=";", encoding="utf-8-sig")
raw["valor"] = pd.to_numeric(raw["valor"], errors="coerce")
raw["Any"] = raw["semestre"].str[3:].astype(int)
check(set(raw["Catalunya"]) == {"Catalunya"}, "raw population: only the territory Catalunya")
five = raw[(raw["sexe"] == "total") & (raw["edat quinquennal"] != "total")]
tot = raw[(raw["sexe"] == "total") & (raw["edat quinquennal"] == "total")].set_index("Any")["valor"]
check(five.groupby("Any")["edat quinquennal"].nunique().eq(21).all(), "21 five-year classes per year")
check((five.groupby("Any")["valor"].sum() == tot).all(), "sum of five-year classes == official total, every year")
prov = sorted(raw.loc[raw["estat"] == "p", "Any"].unique())
check(prov == [LAST_POP_YEAR + 1] and prov, f"only {LAST_POP_YEAR + 1} is provisional (LAST_POP_YEAR={LAST_POP_YEAR})")

mig = pd.read_csv(RAW / "migracions_idescat_tots_els_anys.csv", sep=";", encoding="utf-8-sig")
for c in [c for c in mig.columns if c not in ("Any", "Grup_edat")]:
    mig[c] = pd.to_numeric(mig[c].astype(str).str.replace(r"[^0-9\-]", "", regex=True))
real, dropped = drop_repeated_tail(mig[mig["Grup_edat"] != "Total"])
check(int(real["Any"].max()) == LAST_FLOW_YEAR, f"last real migration year is {LAST_FLOW_YEAR} (dropped copies: {dropped})")
check((mig["Immigracions_total"] - mig["Emigracions_total"] == mig["Saldo_migratori_total"]).all(), "saldo == immigracions - emigracions")

p = pd.read_csv(PROC, sep=";", encoding="utf-8-sig")
g = p[p["Grup_edat"].isin(GROUPS)]
check(len(g) == 6 * (LAST_POP_YEAR - 2012 + 1) + 6 * (p["Any"].max() - LAST_POP_YEAR), "six age groups for every year in processed table")
tt = p[p["Grup_edat"] == "Total"].set_index("Any")["Poblacio_total"]
check((g.groupby("Any")["Poblacio_total"].sum() == tt).all(), "six groups add up to Total, every year")
check(g.loc[g["Any"] > LAST_FLOW_YEAR, "Saldo_migratori_total"].isna().all(), f"no migration flows after {LAST_FLOW_YEAR}")
check(g.loc[g["Any"] <= LAST_FLOW_YEAR, "Saldo_migratori_total"].notna().all(), f"flows present for 2012-{LAST_FLOW_YEAR}")
print()
sys.exit(1 if errors else 0)
