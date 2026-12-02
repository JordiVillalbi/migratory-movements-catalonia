from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.patches import Patch

ROOT_DIR = Path(__file__).resolve().parents[2]
CSV = ROOT_DIR / "data" / "raw" / "migration" / "saldo_extern_comarques.csv"

# Períodes sense solapament; el 2021 és una ruptura de font de l'INE
PERIODES = [
    ("2002–2008", 2002, 2008),
    ("2009–2016", 2009, 2016),
    ("2017–2019", 2017, 2019),
    ("2020–2021", 2020, 2021),
    ("2022", 2022, 2022),
]

df = pd.read_csv(CSV)
df["Codi"] = df["Codi"].astype(str).str.zfill(2)


def taxa(ini, fi):
    """Taxa del període = suma de saldos / suma de població-any, per 1.000."""
    s = df[df["Any"].between(ini, fi)].groupby("Codi")[["Saldo_ext", "Poblacio"]].sum()
    return s["Saldo_ext"] / s["Poblacio"] * 1000


url = (
    "https://services.arcgis.com/fwF8e4aLR6TRWtqM/"
    "arcgis/rest/services/comarques_catalunya_etiquetes/"
    "FeatureServer/0/query?"
    "where=1%3D1&outFields=CODICOMAR,NOMCOMAR"
    "&returnGeometry=true&outSR=4326&f=geojson"
)
gdf = gpd.read_file(url)
gdf["Codi"] = gdf["CODICOMAR"].astype(str).str.zfill(2)

for titol, ini, fi in PERIODES:
    gdf[titol] = gdf["Codi"].map(taxa(ini, fi))

gdf = gdf.to_crs(epsg=25831)

# Escala única, simètrica al voltant de 0 i retallada al percentil 95
cols = [p[0] for p in PERIODES]
lim = np.nanpercentile(np.abs(gdf[cols].to_numpy(float)), 95)
norm = Normalize(vmin=-lim, vmax=lim)
cmap = "RdBu"

# Figura: quadrícula 3 files x 2 columnes, 5 mapes + 1 espai per a la llegenda
fig, axes = plt.subplots(3, 2, figsize=(8, 11.5), layout="constrained")
fig.get_layout_engine().set(wspace=0.02, hspace=0.03)
LLETRES = "abcde"

for ax, lletra, (titol, ini, fi) in zip(axes.flat, LLETRES, PERIODES):
    gdf.plot(
        column=titol, cmap=cmap, norm=norm,
        linewidth=0.4, edgecolor="0.35",
        missing_kwds={"color": "lightgrey", "edgecolor": "0.5", "hatch": "///"},
        ax=ax,
    )
    ax.set_title(f"({lletra}) {titol}", fontsize=13, fontweight="bold")
    ax.set_axis_off()

# Sisè espai (fila 3, columna 2): barra de color horitzontal + "No data"
ax_leg = axes[2, 1]
ax_leg.set_axis_off()

cax = ax_leg.inset_axes([0.05, 0.5, 0.9, 0.05])
sm = ScalarMappable(norm=norm, cmap=cmap)
fig.colorbar(sm, cax=cax, orientation="horizontal", extend="both")
cax.set_xlabel("People per 1,000 inhabitants per year", fontsize=12)

ax_leg.legend(
    handles=[Patch(facecolor="lightgrey", edgecolor="0.5", hatch="///",
                   label="No data")],
    loc="center", bbox_to_anchor=(0.5, 0.3), frameon=False, fontsize=12,
)


ruta_figura = ROOT_DIR / "results" / "figures" / "mapa_saldo_extern_5periodes.png"
ruta_figura.parent.mkdir(parents=True, exist_ok=True)
plt.savefig(ruta_figura, dpi=300, bbox_inches="tight")
plt.show()