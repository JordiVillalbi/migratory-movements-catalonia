"""Reproduce the data processing and the two figures of the mini-article, in order.

    python scripts/run_paper_pipeline.py              # uses the raw files in data/raw/demografia/
    python scripts/run_paper_pipeline.py --download   # also re-downloads migration table 6382 (internet)

The population table (IDESCAT 9124) was downloaded manually: see data/raw/demografia/README.md.
Outputs: data/processed/demografia/estudi_impacte_migracions.csv and
         results/figures/fig_heatmap_taxa_migratoria.png, results/figures/fig_evolucio_composicio_edat.png
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "scripts" / "Data_processing"
steps = []
if "--download" in sys.argv:
    steps.append("composicio_edat_sexe.py")        # existing downloader (table 6382), unchanged
steps += ["dades_edat_pob_total.py",               # five-year population -> six age groups
          "analitzar_demografia.py",               # merge population + migration
          "check_data.py",                         # sanity checks (fails loudly)
          "../Image_creation/figures_paper.py"]                      # the two figures
for s in steps:
    print(f"\n=== {s} ===", flush=True)
    subprocess.run([sys.executable, str(D / s)], check=True, cwd=ROOT)
print("\nDone.")
