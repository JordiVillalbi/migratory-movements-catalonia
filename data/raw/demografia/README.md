# Raw demography data used in the mini-article

| File | Source | How it was obtained |
|---|---|---|
| `poblacio_raw_idescat.csv` | IDESCAT, *Estimacions de població* (table 9124): population by sex and five-year age group, Catalonia | **Downloaded manually** from the IDESCAT website (11 November 2026), as a `;`-separated CSV without header handling. Columns: `semestre; Catalunya; edat quinquennal; sexe; concepte; estat; valor`. Periods `S1/2012`–`S1/2026` (`S1` = population on 1 January), sexes `homes`/`dones`/`total`, all 21 five-year classes plus `total`. `estat = p` marks provisional values (only 2026). |
| `migracions_idescat_tots_els_anys.csv` | IDESCAT, *Migracions. Sexe i grups d'edat* (table 6382), derived from INE migration statistics | `python scripts/Data_processing/composicio_edat_sexe.py` (one request per year, 2005 onwards). IDESCAT answers requests for years that do not exist yet with a copy of the last real year, so the file contains **repeated copies of 2024 for 2025 and 2026**. They are detected and discarded automatically when the data are merged (`idescat_utils.drop_repeated_tail`, used by `analitzar_demografia.py`); the file is kept as downloaded. |
| `poblacio_idescat_agrupada.csv` | derived | `python scripts/Data_processing/dades_edat_pob_total.py` groups the five-year classes into the six age groups of table 6382. |

Integrity of the two downloaded files: `sha256sum -c CHECKSUMS.sha256` (run inside this folder).

`creixement_nat_pob.csv` and `estructura_edat.csv` are not used by the mini-article.
