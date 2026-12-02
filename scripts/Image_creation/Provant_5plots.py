from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

# ------------------------------------------------------------------
# 1. PATHS
# ------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_PATH = BASE_DIR / "data" / "processed" / "demografia" / "estudi_impacte_migracions.csv"
FIGURES_DIR = BASE_DIR / "results" / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------
# 2. STYLE
# One colour = one meaning across ALL figures (Okabe-Ito, colour-blind safe):
#   BLUE   -> immigration / net migration gain
#   ORANGE -> emigration / net migration loss
#   GRAY   -> residents (the population itself)
#   DARK   -> reference lines and observed population
# ------------------------------------------------------------------
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#444444",
    "axes.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlesize": 10.5,
    "axes.labelsize": 9.5,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9,
    "grid.color": "#E6E6E6",
    "grid.linewidth": 0.6,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.2,
    "savefig.facecolor": "white",
})

BLUE = "#0072B2"
ORANGE = "#E69F00"
GRAY = "#9AA3AB"
DARK = "#222222"

SOURCE_TEXT = "Source: IDESCAT. Observed data 2012–2024, demographic projections 2025–2026."

AGE_MAP_EN = {
    "De 0 a 14 anys": "0–14",
    "De 15 a 29 anys": "15–29",
    "De 30 a 34 anys": "30–34",
    "De 35 a 44 anys": "35–44",
    "De 45 a 59 anys": "45–59",
    "De 60 anys i més": "60+",
}
AGE_ORDER = list(AGE_MAP_EN.values())

# Width (in years) of each age bracket, to compare brackets of unequal size
INTERVAL_WIDTH = {"0–14": 15, "15–29": 15, "30–34": 5, "35–44": 10, "45–59": 15, "60+": 25}

PANEL_YEARS = (2015, 2020, 2024)


# ------------------------------------------------------------------
# 3. HELPERS
# ------------------------------------------------------------------
def layout(fig, title, subtitle, top_in=1.0, bottom_in=1.1, footnote=None):
    """Left-aligned title + subtitle on top, source at the bottom (sizes in inches)."""
    h = fig.get_figheight()
    fig.text(0.01, 1 - 0.12 / h, title, fontsize=13, fontweight="bold", ha="left", va="top")
    fig.text(0.01, 1 - 0.50 / h, subtitle, fontsize=9.5, color="#555555", ha="left", va="top")
    fig.subplots_adjust(top=1 - top_in / h, bottom=bottom_in / h)
    text = SOURCE_TEXT if footnote is None else f"{footnote}\n{SOURCE_TEXT}"
    fig.text(0.01, 0.10 / h, text, fontsize=8, color="#666666", ha="left", va="bottom")


def thousands(x, _pos):
    return "0" if x == 0 else f"{abs(x) / 1000:.0f}k"


def nice_limit(value, step):
    return float(np.ceil(value / step) * step)


def age_panels(years, xlim, xlabel):
    """Row of horizontal-bar panels sharing the age axis (used by figure 1)."""
    fig, axes = plt.subplots(1, len(years), figsize=(13, 4.6), sharey=True, sharex=True)
    y = np.arange(len(AGE_ORDER))
    for ax, year in zip(axes, years):
        ax.axvline(0, color="#444444", linewidth=0.9)
        ax.set_xlim(*xlim)
        ax.xaxis.set_major_formatter(mtick.FuncFormatter(thousands))
        ax.grid(axis="x")
        ax.set_axisbelow(True)
        ax.set_title(str(year), loc="left", fontweight="bold")
        ax.set_xlabel(xlabel)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(AGE_ORDER)
    axes[0].set_ylabel("Age group (years)")
    return fig, axes, y


def bottom_legend(fig, ax, ncol=3):
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="lower center", ncol=ncol,
               bbox_to_anchor=(0.5, 0.45 / fig.get_figheight()))


# ------------------------------------------------------------------
# 4. DATA
# ------------------------------------------------------------------
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";")
    df = df[df["Grup_edat"].isin(AGE_MAP_EN)].copy()
    df["Age_group"] = pd.Categorical(
        df["Grup_edat"].map(AGE_MAP_EN), categories=AGE_ORDER, ordered=True
    )
    df = df.sort_values(["Any", "Age_group"]).reset_index(drop=True)
    df["Interval_years"] = df["Age_group"].map(INTERVAL_WIDTH).astype(int)
    df["Migration_rate_%"] = df["Saldo_migratori_total"] / df["Poblacio_total"] * 100
    return df


# ------------------------------------------------------------------
# FIGURE 1: WHO MOVES? Migration flows by age
# ------------------------------------------------------------------
def plot_migration_flows(df: pd.DataFrame, output_path: Path, years=PANEL_YEARS):
    sub = df[df["Any"].isin(years)].copy()
    w = sub["Interval_years"]
    sub["imm"] = sub["Immigracions_total"] / w
    sub["emi"] = sub["Emigracions_total"] / w
    sub["net"] = sub["Saldo_migratori_total"] / w

    lim = nice_limit(max(sub["imm"].max(), sub["emi"].max()) * 1.05, 2000)
    fig, axes, y = age_panels(years, (-lim, lim), "← emigration        immigration →")

    for ax, year in zip(axes, years):
        d = sub[sub["Any"] == year].sort_values("Age_group")
        ax.barh(y, -d["emi"], height=0.6, color=ORANGE, label="Emigration")
        ax.barh(y, d["imm"], height=0.6, color=BLUE, label="Immigration")
        ax.scatter(d["net"], y, s=36, color=DARK, edgecolor="white", linewidth=1, zorder=5,
                   label="Net balance (immigration − emigration)")

    bottom_legend(fig, axes[0])
    layout(fig,
           "Migration flows grew in every age group, with the largest net gains at ages 15–34",
           "People per single year of age, Catalonia",
           bottom_in=1.4,
           footnote="Brackets of unequal width are divided by their number of years; 60+ is spread over 25 years by convention.")
    fig.savefig(output_path)
    plt.close(fig)


# ------------------------------------------------------------------
# FIGURE 2: WHO LIVES HERE vs. WHO ARRIVES? Share of residents vs. share of net migration
# Shares are computed on the TOTAL of each group (not per year of age), so they are real
# percentages. The ratio on the right does the comparison for brackets of unequal width.
# ------------------------------------------------------------------
def plot_share_comparison(df: pd.DataFrame, output_path: Path, year: int = 2024):
    d = df[df["Any"] == year].sort_values("Age_group")
    pop_share = d["Poblacio_total"].values / d["Poblacio_total"].sum() * 100
    mig_share = d["Saldo_migratori_total"].values / d["Saldo_migratori_total"].sum() * 100
    ratio = mig_share / pop_share

    young = d["Age_group"].isin(["15–29", "30–34"]).values
    pop_young, mig_young = pop_share[young].sum(), mig_share[young].sum()

    y = np.arange(len(AGE_ORDER))
    h = 0.36
    fig, ax = plt.subplots(figsize=(10, 5))

    idx = np.where(young)[0]
    ax.axhspan(idx.min() - 0.5, idx.max() + 0.5, color="#EEF3F8", zorder=0)
    ax.barh(y - h / 2, pop_share, h, color=GRAY, label=f"Share of residents ({year})", zorder=3)
    ax.barh(y + h / 2, mig_share, h, color=BLUE, label=f"Share of net migration ({year})", zorder=3)

    xmax = nice_limit(max(pop_share.max(), mig_share.max()) * 1.12, 5)
    for yi, ps, ms, r in zip(y, pop_share, mig_share, ratio):
        ax.text(ps + 0.4, yi - h / 2, f"{ps:.0f}%", va="center", fontsize=8.5, color="#555555")
        ax.text(ms + 0.4, yi + h / 2, f"{ms:.0f}%", va="center", fontsize=8.5, color=BLUE, fontweight="bold")
        ax.text(1.03, yi, f"×{r:.1f}", transform=ax.get_yaxis_transform(), va="center",
                ha="left", fontsize=10, fontweight="bold", color=DARK)
    ax.text(1.03, 1.0, "Migration share\n÷ resident share", transform=ax.transAxes,
            va="bottom", ha="left", fontsize=8.5, color="#555555")

    ax.set_yticks(y)
    ax.set_yticklabels(AGE_ORDER)
    ax.set_ylabel("Age group (years)")
    ax.set_xlim(0, xmax)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_xlabel("Share of the total across all age groups")
    ax.grid(axis="x", zorder=1)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper right", bbox_to_anchor=(0.97, 1.0))

    layout(fig,
           f"Ages 15–34 are {pop_young:.0f}% of residents but {mig_young:.0f}% of net migration",
           f"Share of resident population vs. share of net migration balance, by age group, {year}",
           top_in=1.0, bottom_in=1.2,
           footnote="Shares of unequal-width brackets are not directly comparable across groups; "
                    "compare the two bars of each group, or read the ratio. Shaded: ages 15–34.")
    fig.savefig(output_path)
    plt.close(fig)


# ------------------------------------------------------------------
# FIGURE 3: HOW INTENSE? Net migration rate by age and year
# ------------------------------------------------------------------
def plot_migration_rate_heatmap(df: pd.DataFrame, output_path: Path):
    pivot = df.pivot(index="Age_group", columns="Any", values="Migration_rate_%").iloc[::-1]

    cmap = LinearSegmentedColormap.from_list("orange_blue", [ORANGE, "#F7F7F7", BLUE])
    lim = nice_limit(np.abs(pivot.values).max(), 0.5)

    fig, ax = plt.subplots(figsize=(11, 4.4))
    sns.heatmap(pivot, annot=True, fmt=".1f", cmap=cmap, vmin=-lim, vmax=lim, center=0,
                linewidths=1, linecolor="white", annot_kws={"size": 8.5},
                cbar_kws={"label": "Net migration rate (% of the age group)", "shrink": 0.9}, ax=ax)

    ax.set_xlabel("")
    ax.set_ylabel("Age group (years)")
    ax.tick_params(axis="y", rotation=0)
    ax.tick_params(axis="x", rotation=0, labelsize=8.5)

    h = fig.get_figheight()
    fig.subplots_adjust(top=1 - 0.25 / h, bottom=0.85 / h)
    fig.text(0.01, 0.10 / h, SOURCE_TEXT, fontsize=8, color="#666666", ha="left", va="bottom")

    fig.savefig(output_path)
    plt.close(fig)
# ------------------------------------------------------------------
# FIGURE 4: WHAT DOES IT CHANGE? Population with vs. without net migration
# ------------------------------------------------------------------
def plot_population_with_without_migration(df: pd.DataFrame, output_path: Path):
    d = df.copy()
    g = d.groupby("Age_group", observed=False)["Saldo_migratori_total"]
    # migration accumulated from 2013 onwards (2012 is the base year, so it starts at 100)
    d["cum_mig"] = g.cumsum() - g.transform("first")
    d["pop_no_mig"] = d["Poblacio_total"] - d["cum_mig"]

    base = d[d["Any"] == d["Any"].min()].set_index("Age_group")["Poblacio_total"]
    base = base.reindex(d["Age_group"]).values
    d["idx_real"] = d["Poblacio_total"].values / base * 100
    d["idx_no"] = d["pop_no_mig"].values / base * 100

    # common Y range computed from the data so no curve or label is ever clipped
    lo = np.floor((min(d["idx_real"].min(), d["idx_no"].min()) - 4) / 10) * 10
    hi = np.ceil((max(d["idx_real"].max(), d["idx_no"].max()) + 4) / 10) * 10

    fig, axes = plt.subplots(2, 3, figsize=(12, 6.6), sharex=True, sharey=True)
    for ax, group in zip(axes.flat, AGE_ORDER):
        s = d[d["Age_group"] == group].sort_values("Any")

        ax.axhline(100, color="#BBBBBB", linewidth=0.8, linestyle=":")
        ax.axvspan(2024.5, s["Any"].max(), color="#000000", alpha=0.05, linewidth=0)
        ax.fill_between(s["Any"], s["idx_no"], s["idx_real"], where=s["idx_real"] >= s["idx_no"],
                        color=BLUE, alpha=0.18, linewidth=0, interpolate=True,
                        label="Added by net migration")
        ax.fill_between(s["Any"], s["idx_no"], s["idx_real"], where=s["idx_real"] < s["idx_no"],
                        color=ORANGE, alpha=0.25, linewidth=0, interpolate=True,
                        label="Lost to net emigration")
        ax.plot(s["Any"], s["idx_no"], color=GRAY, linewidth=1.5, linestyle="--",
                label="Without net migration after 2012")
        ax.plot(s["Any"], s["idx_real"], color=DARK, linewidth=2, label="Observed / projected")

        end_real, end_no = s["idx_real"].iloc[-1], s["idx_no"].iloc[-1]
        x_end = s["Any"].max() + 0.3
        ax.text(x_end, end_real, f"{end_real - 100:+.0f}%", color=DARK, fontsize=8.5,
                fontweight="bold", va="center", clip_on=False)
        if abs(end_real - end_no) > 4:
            ax.text(x_end, end_no, f"{end_no - 100:+.0f}%", color="#6B747C", fontsize=8.5,
                    va="center", clip_on=False)

        ax.set_title(f"{group} years", loc="left", fontweight="bold")
        ax.set_xlim(2012, 2026)
        ax.set_ylim(lo, hi)
        ax.set_xticks([2012, 2016, 2020, 2024])
        ax.grid(axis="y")
        ax.set_axisbelow(True)

    for ax in axes[:, 0]:
        ax.set_ylabel("Population index (2012 = 100)")
    axes[0, 0].text(2024.7, lo + 2, "proj.", fontsize=7.5, color="#555555")

    handles, labels = axes[0, 1].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="lower center", ncol=4,
               bbox_to_anchor=(0.5, 0.45 / fig.get_figheight()))
    fig.subplots_adjust(wspace=0.35, hspace=0.3)
    layout(fig,
           "Net migration since 2012 has offset population losses in every age group under 45",
           "Population index (2012 = 100), with and without the net migration accumulated since 2012",
           top_in=1.0, bottom_in=1.35,
           footnote="Simplified counterfactual: subtracts accumulated net migration from each bracket and does not follow migrants as they age.")
    fig.savefig(output_path)
    plt.close(fig)


# ------------------------------------------------------------------
# MAIN
# ------------------------------------------------------------------
if __name__ == "__main__":
    data = load_data(DATA_PATH)

    plot_migration_flows(data, FIGURES_DIR / "01_fluxos_migratoris_edat.png")
    plot_share_comparison(data, FIGURES_DIR / "02_poblacio_vs_migracio.png")
    plot_migration_rate_heatmap(data, FIGURES_DIR / "03_heatmap_taxa_migratoria.png")
    plot_population_with_without_migration(data, FIGURES_DIR / "04_evolucio_composicio_edat.png")

    print(f"Charts saved in: {FIGURES_DIR}")