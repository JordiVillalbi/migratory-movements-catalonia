from figures_paper import DATA_PATH, LAST_POP_YEAR, load_data, add_counterfactual

d = add_counterfactual(load_data(DATA_PATH))
a = d[d["Any"] == 2012].set_index("Age_group")
b = d[d["Any"] == LAST_POP_YEAR].set_index("Age_group")
chg = (b.pop_no_mig / a.Poblacio_total - 1) * 100
s0 = b.pop_no_mig / b.pop_no_mig.sum() * 100
cum = b.cum_mig.sum()

for m, v in zip("ABCDEF", chg):
    print(rf"\newcommand{{\cf{m}}}{{${v:+.1f}$}}")
print(rf"\newcommand{{\cfTot}}{{${(b.pop_no_mig.sum() / a.Poblacio_total.sum() - 1) * 100:+.1f}$}}")
print(rf"\newcommand{{\cumMigK}}{{{cum / 1000:.0f}}}")
print(rf"\newcommand{{\migShare}}{{{cum / (b.Poblacio_total.sum() - a.Poblacio_total.sum()) * 100:.0f}}}")
print(rf"\newcommand{{\cfShareOld}}{{{s0.iloc[5]:.1f}}}")
print(rf"\newcommand{{\cfShareChild}}{{{s0.iloc[0]:.1f}}}")
print(rf"\newcommand{{\cfShareWA}}{{{s0.iloc[1:4].sum():.1f}}}")