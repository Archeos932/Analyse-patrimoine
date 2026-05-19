import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

try:
    from rich.console import Console
    from rich.table import Table
    from rich import box
    RICH = True
except ImportError:
    RICH = False

from data_pea import PARAMETRES, VALEUR_ACTUELLE_TOTALE, CAPITAL_INVESTI

console = Console() if RICH else None

VERSEMENT_MENSUEL = PARAMETRES["versement_mensuel_defaut"]
HORIZON_ANNEES = PARAMETRES["horizon_annees"]
PLAFOND_PEA = PARAMETRES["plafond_pea"]
SCENARIOS = PARAMETRES["taux_scenarios"]
JALONS = [5, 10, 20, 30, HORIZON_ANNEES]
COULEURS_SCENARIOS = {"pessimiste": "#e74c3c", "neutre": "#3498db", "optimiste": "#2ecc71"}


def simuler_dca(valeur_initiale, versement_mensuel, taux_annuel, horizon_annees,
                plafond=PLAFOND_PEA, capital_deja_verse=CAPITAL_INVESTI):
    taux_mensuel = (1 + taux_annuel) ** (1 / 12) - 1
    valeur = valeur_initiale
    total_verse = capital_deja_verse
    annee_plafond = None
    valeurs_annuelles = [valeur]

    for mois in range(1, horizon_annees * 12 + 1):
        if total_verse < plafond:
            versement = min(versement_mensuel, plafond - total_verse)
            valeur += versement
            total_verse += versement
            if total_verse >= plafond and annee_plafond is None:
                annee_plafond = mois / 12
        valeur *= (1 + taux_mensuel)
        if mois % 12 == 0:
            valeurs_annuelles.append(valeur)

    return list(range(0, horizon_annees + 1)), valeurs_annuelles, total_verse, annee_plafond


def extraire_jalons(annees, valeurs, jalons):
    return {j: valeurs[j] for j in jalons if j < len(valeurs)}


def afficher_tableau(resultats: dict):
    if RICH:
        table = Table(title="Simulation DCA — Jalons de valeur", box=box.ROUNDED)
        table.add_column("Jalon", justify="center", style="bold")
        for scenario in SCENARIOS:
            table.add_column(scenario.capitalize(), justify="right")
        for jalon in JALONS:
            row = [f"{jalon} ans"]
            for scenario in SCENARIOS:
                row.append(f"{resultats[scenario]['jalons'].get(jalon, 0):,.0f} €")
            table.add_row(*row)
        console.print(table)
        console.print()

        table2 = Table(title="Résumé à l'horizon final", box=box.ROUNDED)
        table2.add_column("Scénario", style="bold")
        table2.add_column("Taux", justify="right")
        table2.add_column("Valeur finale", justify="right")
        table2.add_column("Total versé", justify="right")
        table2.add_column("Plus-value", justify="right")
        table2.add_column("×", justify="right")
        table2.add_column("Plafond", justify="center")
        for scenario, taux in SCENARIOS.items():
            res = resultats[scenario]
            pv = res["valeur_finale"] - res["total_verse"]
            mult = res["valeur_finale"] / res["total_verse"]
            c = {"pessimiste": "red", "neutre": "cyan", "optimiste": "green"}[scenario]
            plafond_str = f"~{res['annee_plafond']:.0f} ans" if res["annee_plafond"] else "Non atteint"
            table2.add_row(
                f"[{c}]{scenario.capitalize()}[/{c}]", f"{taux*100:.0f}%",
                f"[{c}]{res['valeur_finale']:,.0f} €[/{c}]", f"{res['total_verse']:,.0f} €",
                f"{pv:,.0f} €", f"×{mult:.1f}", plafond_str,
            )
        console.print(table2)
    else:
        for jalon in JALONS:
            row = f"{jalon} ans   "
            for scenario in SCENARIOS:
                row += f"{resultats[scenario]['jalons'].get(jalon, 0):>15,.0f} €"
            print(row)


def graphique_dca(resultats: dict):
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    fig.patch.set_facecolor("white")

    ax = axes[0]
    ax.set_facecolor("white")
    for scenario, taux in SCENARIOS.items():
        res = resultats[scenario]
        ax.plot(res["annees"], res["valeurs"],
                label=f"{scenario.capitalize()} ({taux*100:.0f}%)",
                color=COULEURS_SCENARIOS[scenario], linewidth=2.2)
        if res["annee_plafond"]:
            ax.axvline(res["annee_plafond"], color=COULEURS_SCENARIOS[scenario],
                       linestyle=":", linewidth=0.8, alpha=0.5)

    verses_annuels = [min(CAPITAL_INVESTI + VERSEMENT_MENSUEL * 12 * a, PLAFOND_PEA)
                      for a in range(HORIZON_ANNEES + 1)]
    ax.fill_between(range(HORIZON_ANNEES + 1), verses_annuels, alpha=0.12, color="gray", label="Capital versé")
    ax.axhline(PLAFOND_PEA, color="black", linestyle="--", linewidth=0.9, label=f"Plafond PEA ({PLAFOND_PEA/1000:.0f}k€)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x/1000:.0f}k€"))
    ax.set_xlabel("Années")
    ax.set_ylabel("Valeur du portefeuille")
    ax.set_title(f"Projection DCA — {VERSEMENT_MENSUEL} €/mois sur {HORIZON_ANNEES} ans", fontsize=12, fontweight="bold")
    ax.legend(frameon=False, fontsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax2 = axes[1]
    ax2.set_facecolor("white")
    x = np.arange(len(JALONS))
    width = 0.28
    offsets = [-width, 0, width]
    for i, (scenario, taux) in enumerate(SCENARIOS.items()):
        vals = [resultats[scenario]["jalons"].get(j, 0) / 1000 for j in JALONS]
        bars = ax2.bar(x + offsets[i], vals, width,
                       label=f"{scenario.capitalize()} ({taux*100:.0f}%)",
                       color=COULEURS_SCENARIOS[scenario], alpha=0.85, edgecolor="white")
        for bar in bars:
            h = bar.get_height()
            if h > 0:
                ax2.text(bar.get_x() + bar.get_width() / 2, h + 1,
                         f"{h:.0f}k", ha="center", va="bottom", fontsize=7)
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"{j} ans" for j in JALONS])
    ax2.set_ylabel("Valeur (k€)")
    ax2.set_title("Valeur aux jalons clés", fontsize=12, fontweight="bold")
    ax2.legend(frameon=False, fontsize=9)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    plt.tight_layout()
    return fig


def run(show: bool = True, versement: float = None):
    v = versement or VERSEMENT_MENSUEL
    if RICH:
        console.print(f"\n[bold]Simulation DCA — {v} €/mois, horizon {HORIZON_ANNEES} ans[/bold]")
        console.print(f"[dim]Valeur de départ : {VALEUR_ACTUELLE_TOTALE:,.2f} €  |  Capital versé : {CAPITAL_INVESTI:,.0f} €[/dim]\n")

    resultats = {}
    for scenario, taux in SCENARIOS.items():
        annees, valeurs, total_verse, annee_plafond = simuler_dca(VALEUR_ACTUELLE_TOTALE, v, taux, HORIZON_ANNEES)
        resultats[scenario] = {
            "taux": taux, "annees": annees, "valeurs": valeurs,
            "valeur_finale": valeurs[-1], "total_verse": total_verse,
            "jalons": extraire_jalons(annees, valeurs, JALONS),
            "annee_plafond": annee_plafond,
        }

    afficher_tableau(resultats)
    figs = [graphique_dca(resultats)]
    if show:
        plt.show()
    return figs


if __name__ == "__main__":
    run()
