from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap

# ------------------------------------------------------------------
# PATHS
# ------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parents[2]
DATA_PATH = BASE_DIR / "data" / "processed" / "demografia" / "estudi_impacte_migracions.csv"
FIGURES_DIR = BASE_DIR / "results" / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------
# STYLE (Okabe-Ito, colour-blind safe)
# ------------------------------------------------------------------
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#444444",
    "axes.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "grid.color": "#E6E6E6",
    "grid.linewidth": 0.6,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.2,
    "savefig.facecolor": "white",
})

BLUE, ORANGE, GRAY, DARK = "#0072B2", "#E69F00", "#9AA3AB", "#222222"

AGE_MAP_EN = {
    "De 0 a 14 anys": "0–14",
    "De 15 a 29 anys": "15–29",
    "De 30 a 34 anys": "30–34",
    "De 35 a 44 anys": "35–44",
    "De 45 a 59 anys": "45–59",
    "De 60 anys i més": "60+",
}
AGE_ORDER = list(AGE_MAP_EN.values())
LAST_OBSERVED_YEAR = 2024  # 2025-2026 are IDESCAT projections


# ------------------------------------------------------------------
# DATA
# ------------------------------------------------------------------
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";")
    df = df[df["Grup_edat"].isin(AGE_MAP_EN)].copy()
    df["Age_group"] = pd.Categorical(
        df["Grup_edat"].map(AGE_MAP_EN), categories=AGE_ORDER, ordered=True
    )
    df = df.sort_values(["Any", "Age_group"]).reset_index(drop=True)
    # net migration rate (%) = annual net balance / population of the same group and year
    df["Migration_rate_%"] = df["Saldo_migratori_total"] / df["Poblacio_total"] * 100
    return df


# ------------------------------------------------------------------
# FIGURE A: net migration rate by age group and year
# ------------------------------------------------------------------
def plot_migration_rate_heatmap(df: pd.DataFrame, output_path: Path):
    pivot = df.pivot(index="Age_group", columns="Any", values="Migration_rate_%").iloc[::-1]
    years = list(pivot.columns)

    cmap = LinearSegmentedColormap.from_list("orange_blue", [ORANGE, "#F7F7F7", BLUE])
    lim = float(np.ceil(np.abs(pivot.values).max() / 0.5) * 0.5)

    fig, ax = plt.subplots(figsize=(11, 4.6))
    sns.heatmap(pivot, annot=True, fmt=".1f", cmap=cmap, vmin=-lim, vmax=lim, center=0,
                linewidths=1, linecolor="white", annot_kws={"size": 10},
                cbar_kws={"label": "Net migration rate (% of the age group)", "shrink": 0.9},
                ax=ax)

    # dashed line between observed and projected years
    if max(years) > LAST_OBSERVED_YEAR:
        x_split = years.index(LAST_OBSERVED_YEAR + 1)
        ax.axvline(x_split, color=DARK, linewidth=1.6, linestyle="--")
        ax.text(x_split + 0.1, -0.25, "projections", fontsize=10, color="#555555",
                ha="left", va="bottom")

    ax.set_xlabel("")
    ax.set_ylabel("Age group (years)", fontsize=11)
    ax.tick_params(axis="y", rotation=0, labelsize=11)
    ax.tick_params(axis="x", rotation=0, labelsize=10)
    ax.figure.axes[-1].yaxis.label.set_size(11)  # colourbar label

    fig.savefig(output_path)
    plt.close(fig)


# ------------------------------------------------------------------
# FIGURE B: population with vs. without net migration after 2012
#   P0_t = P_t - sum_{s=2012}^{t-1} S_s      (population is on 1 January)
#   index = P / P_2012 * 100
# ------------------------------------------------------------------
def plot_population_with_without_migration(df: pd.DataFrame, output_path: Path):
    d = df.copy()
    g = d.groupby("Age_group", observed=False)["Saldo_migratori_total"]
    d["cum_mig"] = g.cumsum() - d["Saldo_migratori_total"]  # flows 2012 .. t-1
    d["pop_no_mig"] = d["Poblacio_total"] - d["cum_mig"]

    base = d[d["Any"] == d["Any"].min()].set_index("Age_group")["Poblacio_total"]
    base = base.reindex(d["Age_group"]).values
    d["idx_real"] = d["Poblacio_total"].values / base * 100
    d["idx_no"] = d["pop_no_mig"].values / base * 100

    lo = np.floor((min(d["idx_real"].min(), d["idx_no"].min()) - 4) / 20) * 20
    hi = np.ceil((max(d["idx_real"].max(), d["idx_no"].max()) + 4) / 20) * 20

    fig, axes = plt.subplots(2, 3, figsize=(15, 8.6), sharex=True, sharey=True)
    for ax, group in zip(axes.flat, AGE_ORDER):
        s = d[d["Age_group"] == group].sort_values("Any")
        gain = (s["idx_real"] >= s["idx_no"]).values

        ax.axhline(100, color="#999999", linewidth=1.0, linestyle=":")
        ax.axvspan(LAST_OBSERVED_YEAR + 0.5, s["Any"].max(), color="#000000",
                   alpha=0.06, linewidth=0)
        ax.fill_between(s["Any"], s["idx_no"], s["idx_real"], where=gain, color=BLUE,
                        alpha=0.20, linewidth=0, interpolate=True,
                        label="Added by net migration")
        ax.fill_between(s["Any"], s["idx_no"], s["idx_real"], where=~gain, color=ORANGE,
                        alpha=0.25, linewidth=0, interpolate=True,
                        label="Lost to net emigration")
        ax.plot(s["Any"], s["idx_no"], color=GRAY, linewidth=2.4, linestyle="--",
                label="Without net migration after 2012")
        ax.plot(s["Any"], s["idx_real"], color=DARK, linewidth=3.0,
                label="Observed / projected")

        end_real, end_no = s["idx_real"].iloc[-1], s["idx_no"].iloc[-1]
        x_end = s["Any"].max() + 0.35
        ax.text(x_end, end_real, f"{end_real - 100:+.0f}%", color=DARK, fontsize=15,
                fontweight="bold", va="center", clip_on=False)
        if abs(end_real - end_no) > 4:
            ax.text(x_end, end_no, f"{end_no - 100:+.0f}%", color="#6B747C", fontsize=14,
                    va="center", clip_on=False)

        ax.set_title(f"{group} years", loc="left", fontsize=16, fontweight="bold", pad=12)
        ax.set_xlim(2012, 2026)
        ax.set_ylim(lo, hi)
        ax.set_xticks([2012, 2016, 2020, 2024])
        ax.yaxis.set_major_locator(mtick.MultipleLocator(20))
        ax.tick_params(axis="both", labelsize=14)
        ax.grid(axis="y")
        ax.set_axisbelow(True)

    for ax in axes[:, 0]:
        ax.set_ylabel("Population index (2012 = 100)", fontsize=13)
    axes[0, 0].text(LAST_OBSERVED_YEAR + 0.7, lo + 3, "proj.", fontsize=11, color="#555555")

    handles, labels = axes[0, 1].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="lower center", fontsize=14,
               ncol=4, bbox_to_anchor=(0.5, 0.0))
    fig.subplots_adjust(left=0.07, right=0.92, top=0.94, bottom=0.12, wspace=0.30, hspace=0.30)

    fig.savefig(output_path)
    plt.close(fig)


# ------------------------------------------------------------------
# MAIN
# ------------------------------------------------------------------
if __name__ == "__main__":
    data = load_data(DATA_PATH)
    plot_migration_rate_heatmap(data, FIGURES_DIR / "fig_heatmap_taxa_migratoria.png")
    plot_population_with_without_migration(data, FIGURES_DIR / "fig_evolucio_composicio_edat.png")
    print(f"Figures saved in: {FIGURES_DIR}")