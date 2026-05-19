import argparse
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

try:
    from rich.console import Console
    from rich.table import Table
    from rich import box
    from rich.prompt import FloatPrompt
    RICH = True
except ImportError:
    RICH = False

from data_pea import PARAMETRES, VALEUR_ACTUELLE_TOTALE

console = Console() if RICH else None

SCENARIOS = PARAMETRES["taux_scenarios"]
HORIZON_MAX = PARAMETRES["horizon_annees"]
PLAFOND_PEA = PARAMETRES["plafond_pea"]
VERSEMENTS_TEST = [100, 200, 300, 500]
COULEURS = {"pessimiste": "#e74c3c", "neutre": "#3498db", "optimiste": "#2ecc71"}
COULEURS_VERSEMENTS = ["#3498db", "#e67e22", "#9b59b6", "#1abc9c"]


def valeur_future_mensuelle(valeur_initiale, versement_mensuel, taux_annuel, n_annees):
    r = (1 + taux_annuel) ** (1 / 12) - 1
    n = n_annees * 12
    if r == 0:
        return valeur_initiale + versement_mensuel * n
    return valeur_initiale * (1 + r) ** n + versement_mensuel * ((1 + r) ** n - 1) / r


def versement_necessaire(objectif, valeur_initiale, taux_annuel, n_annees):
    r = (1 + taux_annuel) ** (1 / 12) - 1
    n = n_annees * 12
    manque = objectif - valeur_initiale * (1 + r) ** n
    if manque <= 0:
        return 0.0
    if r == 0:
        return manque / n
    return manque * r / ((1 + r) ** n - 1)


def annees_pour_atteindre(objectif, valeur_initiale, versement_mensuel, taux_annuel,
                           horizon_max=HORIZON_MAX) -> float | None:
    r = (1 + taux_annuel) ** (1 / 12) - 1
    valeur = valeur_initiale
    for mois in range(1, horizon_max * 12 + 1):
        valeur = valeur * (1 + r) + versement_mensuel
        if valeur >= objectif:
            return mois / 12
    return None


def afficher_versements_necessaires(objectif: float):
    if RICH:
        table = Table(title=f"Versement mensuel pour {objectif/1000:.0f}k€", box=box.ROUNDED)
        table.add_column("Scénario", style="bold")
        table.add_column("Taux", justify="right")
        table.add_column("En 20 ans", justify="right")
        table.add_column("En 30 ans", justify="right")
        table.add_column(f"En {HORIZON_MAX} ans", justify="right")
        for scenario, taux in SCENARIOS.items():
            row = [scenario.capitalize(), f"{taux*100:.0f}%"]
            c = {"pessimiste": "red", "neutre": "cyan", "optimiste": "green"}[scenario]
            for annees in [20, 30, HORIZON_MAX]:
                v = versement_necessaire(objectif, VALEUR_ACTUELLE_TOTALE, taux, annees)
                if v > PLAFOND_PEA / 120:
                    row.append("[red]> plafond[/red]")
                elif v <= 0:
                    row.append("[green]Déjà atteint[/green]")
                else:
                    row.append(f"[{c}]{v:,.0f} €/mois[/{c}]")
            table.add_row(*row)
        console.print(table)
    else:
        for scenario, taux in SCENARIOS.items():
            for annees in [20, 30, HORIZON_MAX]:
                v = versement_necessaire(objectif, VALEUR_ACTUELLE_TOTALE, taux, annees)
                print(f"  {scenario} ({taux*100:.0f}%) en {annees} ans : {v:,.0f} €/mois")


def afficher_delais(objectif: float):
    if RICH:
        table = Table(title=f"Délai pour {objectif/1000:.0f}k€ selon le versement", box=box.ROUNDED)
        table.add_column("Versement/mois", style="bold", justify="right")
        for scenario in SCENARIOS:
            table.add_column(scenario.capitalize(), justify="right")
        for versement in VERSEMENTS_TEST:
            row = [f"{versement} €"]
            for scenario, taux in SCENARIOS.items():
                delai = annees_pour_atteindre(objectif, VALEUR_ACTUELLE_TOTALE, versement, taux)
                c = {"pessimiste": "red", "neutre": "cyan", "optimiste": "green"}[scenario]
                row.append(f"[{c}]{delai:.1f} ans[/{c}]" if delai else "[red]> horizon[/red]")
            table.add_row(*row)
        console.print(table)
    else:
        for versement in VERSEMENTS_TEST:
            for scenario, taux in SCENARIOS.items():
                d = annees_pour_atteindre(objectif, VALEUR_ACTUELLE_TOTALE, versement, taux)
                print(f"  {versement}€/mois — {scenario} : {f'{d:.1f} ans' if d else '> horizon'}")


def graphique_objectif(objectif: float):
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    fig.patch.set_facecolor("white")
    annees_ent = np.arange(0, HORIZON_MAX + 1)
    taux_neutre = SCENARIOS["neutre"]

    ax = axes[0]
    ax.set_facecolor("white")
    for i, versement in enumerate(VERSEMENTS_TEST):
        valeurs = [valeur_future_mensuelle(VALEUR_ACTUELLE_TOTALE, versement, taux_neutre, int(a))
                   for a in annees_ent]
        ax.plot(annees_ent, [v / 1000 for v in valeurs],
                label=f"{versement} €/mois", color=COULEURS_VERSEMENTS[i % len(COULEURS_VERSEMENTS)], linewidth=2)
        delai = annees_pour_atteindre(objectif, VALEUR_ACTUELLE_TOTALE, versement, taux_neutre)
        if delai and delai <= HORIZON_MAX:
            v_d = valeur_future_mensuelle(VALEUR_ACTUELLE_TOTALE, versement, taux_neutre, int(delai))
            ax.scatter(delai, v_d / 1000, color=COULEURS_VERSEMENTS[i % len(COULEURS_VERSEMENTS)], s=80, zorder=5)
            ax.annotate(f"{delai:.0f} ans", (delai, v_d / 1000), textcoords="offset points", xytext=(5, 5), fontsize=8)

    ax.axhline(objectif / 1000, color="black", linestyle="--", linewidth=1.2, label=f"Objectif : {objectif/1000:.0f}k€")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}k€"))
    ax.set_xlabel("Années")
    ax.set_ylabel("Valeur du portefeuille")
    ax.set_title(f"Vers {objectif/1000:.0f}k€ selon le versement (scénario neutre {taux_neutre*100:.0f}%)",
                 fontsize=11, fontweight="bold")
    ax.legend(frameon=False, fontsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax2 = axes[1]
    ax2.set_facecolor("white")
    for scenario, taux in SCENARIOS.items():
        valeurs = [valeur_future_mensuelle(VALEUR_ACTUELLE_TOTALE, 200, taux, int(a)) for a in annees_ent]
        ax2.plot(annees_ent, [v / 1000 for v in valeurs],
                 label=f"{scenario.capitalize()} ({taux*100:.0f}%)", color=COULEURS[scenario], linewidth=2)
    ax2.axhline(objectif / 1000, color="black", linestyle="--", linewidth=1.2, label=f"Objectif : {objectif/1000:.0f}k€")
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}k€"))
    ax2.set_xlabel("Années")
    ax2.set_ylabel("Valeur du portefeuille")
    ax2.set_title("Croissance à 200 €/mois selon le scénario", fontsize=11, fontweight="bold")
    ax2.legend(frameon=False, fontsize=9)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    plt.tight_layout()
    return fig


def run(show: bool = True, objectif: float = None):
    if objectif is None:
        if RICH:
            objectif = FloatPrompt.ask("\n[bold]Objectif patrimonial (€)[/bold]", default=500_000)
        else:
            try:
                objectif = float(input("\nObjectif (€) [500000] : ") or 500_000)
            except ValueError:
                objectif = 500_000

    if RICH:
        console.print(f"\n[bold]Objectif : {objectif:,.0f} €[/bold]  [dim]PEA actuel : {VALEUR_ACTUELLE_TOTALE:,.2f} €[/dim]\n")

    afficher_versements_necessaires(objectif)
    afficher_delais(objectif)
    figs = [graphique_objectif(objectif)]
    if show:
        plt.show()
    return figs


def main():
    parser = argparse.ArgumentParser(description="Calculateur d'objectifs PEA")
    parser.add_argument("--objectif", type=float, default=None)
    args = parser.parse_args()
    run(objectif=args.objectif)


if __name__ == "__main__":
    main()
