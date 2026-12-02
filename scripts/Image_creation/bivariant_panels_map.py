import unicodedata
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap
from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec
from matplotlib.patches import Patch

# ==================================================
# CONFIGURACIÓ
# ==================================================

ROOT = Path(__file__).resolve().parents[2]

CSV_MIGRACIO = ROOT / "data" / "raw" / "migration" / "saldo_extern_comarques.csv"
CSV_ATUR = ROOT / "data" / "processed" / "social" / "atur_comarques.csv"

OUTPUT_FIG = ROOT / "results" / "figures" / "mapa_bivariant_migracio_atur.png"

ANYS_MOSTRAR = [2015, 2019, 2021, 2022]
DPI = 300

# ==================================================
# FUNCIONS AUXILIARS
# ==================================================


def normalitza_nom(nom):
    """Normalitza noms de comarca per poder-los creuar (accents, majúscules, apòstrofs)."""
    nom = unicodedata.normalize("NFKD", str(nom))
    nom = "".join(c for c in nom if not unicodedata.combining(c))
    nom = nom.lower().strip().replace("'", "").replace("’", "")
    if nom in ("val daran", "vall daran"):
        nom = "aran"
    return nom


def classificar(s, talls):
    """0 = Baix, 1 = Mitjà, 2 = Alt, segons els talls (q1, q2). NaN es manté NaN."""
    q1, q2 = talls
    res = pd.Series(np.nan, index=s.index)
    valid = s.notna()
    res.loc[valid] = np.select([s[valid] <= q1, s[valid] <= q2], [0, 1], default=2)
    return res


# ==================================================
# 1. LLEGIR DADES
# ==================================================

df_mig = pd.read_csv(CSV_MIGRACIO)
df_atur = pd.read_csv(CSV_ATUR, encoding="utf-8-sig")

df_mig.columns = df_mig.columns.str.strip()
df_atur.columns = df_atur.columns.str.strip()

df_mig["Codi"] = (
    df_mig["Codi"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(2)
)

# ==================================================
# 2. GEOMETRIES DE LES COMARQUES
# ==================================================

url = (
    "https://services.arcgis.com/fwF8e4aLR6TRWtqM/"
    "arcgis/rest/services/comarques_catalunya_etiquetes/"
    "FeatureServer/0/query?"
    "where=1%3D1&outFields=CODICOMAR,NOMCOMAR"
    "&returnGeometry=true&outSR=4326&f=geojson"
)

gdf = gpd.read_file(url)
gdf["Codi"] = gdf["CODICOMAR"].astype(str).str.zfill(2)
gdf["clau"] = gdf["NOMCOMAR"].map(normalitza_nom)
gdf = gdf.to_crs(epsg=25831)

# ==================================================
# 3. PANEL COMARCA x ANY AMB LES DUES VARIABLES
# ==================================================

mig_all = (
    df_mig.groupby(["Any", "Codi"])[["Saldo_ext", "Poblacio"]].sum().reset_index()
)
mig_all = mig_all.rename(columns={"Any": "any"})
mig_all["any"] = mig_all["any"].astype(int)
mig_all["migracio"] = mig_all["Saldo_ext"] / mig_all["Poblacio"] * 1000

clau_a_codi = gdf.set_index("clau")["Codi"]
atur_df = df_atur.copy()
atur_df["clau"] = atur_df["comarca"].map(normalitza_nom)
atur_df["Codi"] = atur_df["clau"].map(clau_a_codi)

sense_parella = atur_df.loc[atur_df["Codi"].isna(), "comarca"].unique()
if len(sense_parella):
    print("AVÍS: comarques de l'atur que no coincideixen amb el mapa:", list(sense_parella))

atur_df = atur_df.dropna(subset=["Codi"])
atur_df["any"] = atur_df["any"].astype(int)

panel = mig_all.merge(atur_df[["Codi", "any", "total"]], on=["Codi", "any"], how="inner")
panel["atur_1000"] = panel["total"] / panel["Poblacio"] * 1000

anys_disponibles = set(panel["any"].unique())
falten = [a for a in ANYS_MOSTRAR if a not in anys_disponibles]
if falten:
    raise ValueError(f"Aquests anys no tenen dades de les dues fonts: {falten}")

# ==================================================
# 4. TALLS DELS TERCILS (globals, comparables entre panells)
# ==================================================
# Es calculen amb tots els anys disponibles, no només amb els 4 mostrats,
# perquè els tercils representin la distribució de tot el període.

TALLS_MIG = tuple(panel["migracio"].quantile([1 / 3, 2 / 3]).values)
TALLS_ATU = tuple(panel["atur_1000"].quantile([1 / 3, 2 / 3]).values)

# ==================================================
# 5. PALETA BIVARIANT
# ==================================================

# Files: atur (baix -> alt) ; Columnes: migració (baix -> alt)
colors = [
    ["#e8e8e8", "#ace4e4", "#5ac8c8"],
    ["#e4acac", "#a5add3", "#5698b9"],
    ["#c85a5a", "#b66a9c", "#3b4994"],
]

cmap_bivariant = ListedColormap([
    colors[2][0], colors[2][1], colors[2][2],
    colors[1][0], colors[1][1], colors[1][2],
    colors[0][0], colors[0][1], colors[0][2],
])

# ==================================================
# 6. COLORS DE CADA ANY
# ==================================================


def prepara_any(any_):
    d = panel[panel["any"] == any_].set_index("Codi")

    g = gdf.copy()
    g["migracio"] = g["Codi"].map(d["migracio"])
    g["atur_1000"] = g["Codi"].map(d["atur_1000"])

    g["mig_cat"] = classificar(g["migracio"], TALLS_MIG)
    g["atur_cat"] = classificar(g["atur_1000"], TALLS_ATU)

    g["color"] = [
        colors[int(y)][int(x)] if pd.notna(x) and pd.notna(y) else "#d3d3d3"
        for x, y in zip(g["mig_cat"], g["atur_cat"])
    ]
    return g


# ==================================================
# 7. FIGURA: 4 MAPES (2x2) + LLEGENDA A LA DRETA
# ==================================================

fig = plt.figure(figsize=(12, 9), layout="constrained")
gs = GridSpec(2, 3, figure=fig, width_ratios=[1, 1, 0.55])
fig.get_layout_engine().set(wspace=0.02, hspace=0.04)

posicions = [(0, 0), (0, 1), (1, 0), (1, 1)]

for lletra, any_, (r, c) in zip("abcd", ANYS_MOSTRAR, posicions):
    ax = fig.add_subplot(gs[r, c])
    g = prepara_any(any_)
    g.plot(color=g["color"], edgecolor="white", linewidth=0.5, ax=ax)
    ax.set_title(f"({lletra}) {any_}", fontsize=14, fontweight="bold")
    ax.set_axis_off()

# Columna dreta: llegenda bivariant al mig, "No data" a sota
gs_dreta = GridSpecFromSubplotSpec(
    3, 1, subplot_spec=gs[:, 2], height_ratios=[1, 1.3, 1]
)
lax = fig.add_subplot(gs_dreta[1])

lax.imshow(
    np.arange(9).reshape(3, 3),
    cmap=cmap_bivariant,
    interpolation="nearest",
    vmin=0,
    vmax=8,
)
lax.set_xticks([0, 1, 2])
lax.set_yticks([0, 1, 2])
lax.set_xticklabels([
    f"Low\n(< {TALLS_MIG[0]:.1f})",
    f"Medium\n({TALLS_MIG[0]:.1f}–{TALLS_MIG[1]:.1f})",
    f"High\n(> {TALLS_MIG[1]:.1f})",
], fontsize=8)
lax.set_yticklabels([
    f"High\n(> {TALLS_ATU[1]:.0f})",
    f"Medium\n({TALLS_ATU[0]:.0f}–{TALLS_ATU[1]:.0f})",
    f"Low\n(< {TALLS_ATU[0]:.0f})",
], fontsize=8)
lax.set_xlabel("Net external migration\n(per 1,000 inhabitants)", fontsize=12, labelpad=8)
lax.set_ylabel("Registered unemployed\n(per 1,000 inhabitants)", fontsize=12, labelpad=8)
lax.set_title("Bivariate legend", fontsize=13, fontweight="bold", pad=10)
lax.tick_params(length=0)
for spine in lax.spines.values():
    spine.set_visible(False)

nax = fig.add_subplot(gs_dreta[2])
nax.set_axis_off()
nax.legend(
    handles=[Patch(facecolor="#d3d3d3", edgecolor="white", label="No data")],
    loc="upper center",
    frameon=False,
    fontsize=10,
)



OUTPUT_FIG.parent.mkdir(parents=True, exist_ok=True)
plt.savefig(OUTPUT_FIG, dpi=DPI, bbox_inches="tight", facecolor="white")
plt.show()

print(f"Figura desada a {OUTPUT_FIG}")