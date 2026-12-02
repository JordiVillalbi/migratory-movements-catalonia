from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import ticker

ROOT_DIR = Path(__file__).resolve().parents[2]

# Catalan -> English region names (used for the legend and colours)
region_translation = {
    'Amèrica': 'Americas',
    'Resta UE': 'Rest of EU',
    'Àfrica': 'Africa',
    'Àsia i Oceania': 'Asia and Oceania',
    'Resta Europa': 'Rest of Europe',
    'No hi consta': 'Not specified',
    'Baixes per caducitat': 'Expiry-related removals',
}

# Load data
df_immigration = pd.read_csv(
    ROOT_DIR / 'data' / 'processed' / 'migration' / 'immigracions_externes.csv'
)
df_emigration = pd.read_csv(
    ROOT_DIR / 'data' / 'processed' / 'migration' / 'emigracions_externes.csv'
)

# Aggregate immigration and emigration by year and region
immigration_agg = (
    df_immigration.groupby(['any', 'procedencia'])['valor']
    .sum().reset_index()
)

emigration_agg = (
    df_emigration.groupby(['any', 'destinacio'])['valor']
    .sum().reset_index()
)

# Rename columns
taula_immigration = immigration_agg.rename(
    columns={'procedencia': 'regio', 'valor': 'immigracions'}
)

taula_emigration = emigration_agg.rename(
    columns={'destinacio': 'regio', 'valor': 'emigracions'}
)

# Merge all categories, including Baixes per caducitat
total_flux = pd.merge(
    taula_immigration,
    taula_emigration,
    on=['any', 'regio'],
    how='outer'
)

total_flux[['immigracions', 'emigracions']] = (
    total_flux[['immigracions', 'emigracions']].fillna(0)
)

# Translate region names to English (unknown names are kept as they are)
total_flux['regio'] = total_flux['regio'].replace(region_translation)

# Calculate net flux by category
total_flux['flux_net'] = (
    total_flux['immigracions'] - total_flux['emigracions']
)

# IMPORTANT: Include every category from both datasets
regions = sorted(total_flux['regio'].unique())

piv = (
    total_flux.pivot_table(
        index='any',
        columns='regio',
        values='flux_net',
        aggfunc='sum'
    )
    .fillna(0)
    .sort_index()
)

years = piv.index.values

# Calculate total net flux independently from original datasets
immigration_yearly = (
    df_immigration.groupby('any')['valor'].sum()
)

emigration_yearly = (
    df_emigration.groupby('any')['valor'].sum()
)

total_net_flux = (
    immigration_yearly - emigration_yearly
).reindex(years, fill_value=0).values

# Verify that regional contributions equal total net flux
assert np.allclose(
    piv.sum(axis=1).values,
    total_net_flux
), "ERROR: Regional contributions do not match total net flux!"

# Colors
universal_colors = {
    'Americas': '#0072B2',
    'Rest of EU': '#E69F00',
    'Africa': '#009E73',
    'Asia and Oceania': '#CC79A7',
    'Rest of Europe': '#D55E00',
    'Not specified': '#999999',
    'Expiry-related removals': '#56B4E9'
}

# Plot
fig, ax = plt.subplots(figsize=(14, 8))

base_pos = np.zeros(len(years))
base_neg = np.zeros(len(years))

for reg in regions:

    values = piv[reg].values

    pos = np.maximum(values, 0)
    neg = np.minimum(values, 0)

    color = universal_colors.get(reg, '#333333')

    ax.fill_between(
        years, base_pos, base_pos + pos,
        color=color, alpha=0.65, label=reg
    )
    base_pos += pos

    ax.fill_between(
        years, base_neg, base_neg + neg,
        color=color, alpha=0.65
    )
    base_neg += neg

# Total net flux
ax.plot(
    years, total_net_flux,
    color='white', lw=6.5, zorder=9
)

ax.plot(
    years, total_net_flux,
    color='#111111', lw=3.8,
    marker='o', ms=6.5,
    markerfacecolor='white',
    markeredgewidth=2.2,
    label='Total net flux',
    zorder=10
)

# Zero reference line
ax.axhline(0, color='#333333', lw=1.0)

# Event markers
events = [
    (2008, '2008 Financial Crisis'),
    (2020, 'COVID-19 Pandemic'),
    (2022, 'Ukraine War')
]

y_min = min(base_neg.min(), total_net_flux.min())
y_max = max(base_pos.max(), total_net_flux.max())

ax.set_ylim(
    min(y_min * 1.15, -1000),
    y_max * 1.25
)

for year, label in events:

    ax.axvline(
        x=year, color='#222222',
        linestyle='--', linewidth=1.6,
        alpha=0.85, zorder=8
    )

    ax.text(
        year + 0.15, y_max * 1.12,
        label,
        rotation=90,
        verticalalignment='top',
        horizontalalignment='left',
        fontsize=10,
        fontweight='bold',
        color='#222222',
        zorder=12,
        bbox=dict(
            boxstyle='round,pad=0.25',
            facecolor='white',
            edgecolor='#CCCCCC',
            alpha=0.95
        )
    )

# Formatting
ax.set_title(
    'Total Net Migration Flux and Regional Contribution (2005–2024)',
    fontsize=15, fontweight='bold', pad=45
)

ax.set_xlabel('Year', fontsize=11)
ax.set_ylabel('Net migration flux (people)', fontsize=11)

ax.set_xticks(range(2005, 2025))
ax.set_xlim(2004.7, 2024.3)

ax.yaxis.set_major_formatter(
    ticker.FuncFormatter(lambda x, _: f'{int(x):,}')
)

ax.grid(True, linestyle=':', alpha=0.6)
ax.spines[['top', 'right']].set_visible(False)

ax.legend(
    loc='upper center',
    bbox_to_anchor=(0.5, 1.09),
    ncol=4,
    frameon=True,
    facecolor='white',
    edgecolor='#CCCCCC',
    fontsize=10
)

plt.tight_layout()

# Save figure
ruta_figura = (
    ROOT_DIR / 'results' / 'figures' / 'net_flux_stacked_regions.png'
)

ruta_figura.parent.mkdir(parents=True, exist_ok=True)

plt.savefig(ruta_figura, dpi=300, bbox_inches='tight')
plt.show()

# Print annual net flux for verification
print("\nANNUAL TOTAL NET MIGRATION FLUX")
print("--------------------------------")
for year, flux in zip(years, total_net_flux):
    print(f"{year}: {flux:,.0f}")

print(f"\nFigure saved at: {ruta_figura}")