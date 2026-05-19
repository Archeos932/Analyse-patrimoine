import sys
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

try:
    from rich.console import Console
    from rich.table import Table
    from rich import box
    RICH = True
except ImportError:
    RICH = False

try:
    from tabulate import tabulate
    TABULATE = True
except ImportError:
    TABULATE = False

from data_pea import PORTEFEUILLE, CAPITAL_INVESTI, VALEUR_ACTUELLE_TOTALE, DATE_REFERENCE

console = Console() if RICH else None

PALETTE_VERT = "#2ecc71"
PALETTE_ROUGE = "#e74c3c"
COULEURS_LIGNES = ["#3498db", "#e67e22", "#9b59b6", "#1abc9c", "#e74c3c"]


def calculer_metriques_ligne(ligne: dict) -> dict:
    cout_total = ligne["quantite"] * ligne["pru"]
    pv = ligne["valeur_actuelle"] - cout_total
    pct = (pv / cout_total) * 100 if cout_total else 0
    return {
        **ligne,
        "cout_total": round(cout_total, 2),
        "pv_latente": round(pv, 2),
        "rendement_pct": round(pct, 2),
        "poids_pct": round((ligne["valeur_actuelle"] / VALEUR_ACTUELLE_TOTALE) * 100, 2),
    }


def calculer_twr() -> float:
    return (VALEUR_ACTUELLE_TOTALE / CAPITAL_INVESTI - 1) * 100


def afficher_tableau_console(lignes_calculees: list):
    pv_totale = sum(l["pv_latente"] for l in lignes_calculees)
    cout_total_global = sum(l["cout_total"] for l in lignes_calculees)
    rdt_global = (pv_totale / cout_total_global) * 100

    if RICH:
        table = Table(
            title=f"[bold]Portefeuille PEA — {DATE_REFERENCE}[/bold]",
            box=box.ROUNDED,
            show_footer=True,
        )
        table.add_column("Actif", style="bold", footer="TOTAL")
        table.add_column("Qté", justify="right")
        table.add_column("PRU (€)", justify="right")
        table.add_column("Cours (€)", justify="right")
        table.add_column("Valeur (€)", justify="right", footer=f"{VALEUR_ACTUELLE_TOTALE:,.2f}")
        table.add_column("Coût (€)", justify="right", footer=f"{cout_total_global:,.2f}")
        table.add_column("+/- Latente (€)", justify="right", footer=f"[{'green' if pv_totale >= 0 else 'red'}]{pv_totale:+,.2f}[/]")
        table.add_column("Rdt %", justify="right", footer=f"[{'green' if rdt_global >= 0 else 'red'}]{rdt_global:+.2f}%[/]")
        table.add_column("Poids %", justify="right")

        for l in lignes_calculees:
            couleur = "green" if l["pv_latente"] >= 0 else "red"
            table.add_row(
                l["nom"],
                str(l["quantite"]),
                f"{l['pru']:.2f}",
                f"{l['cours_actuel']:.2f}",
                f"{l['valeur_actuelle']:,.2f}",
                f"{l['cout_total']:,.2f}",
                f"[{couleur}]{l['pv_latente']:+,.2f}[/]",
                f"[{couleur}]{l['rendement_pct']:+.2f}%[/]",
                f"{l['poids_pct']:.1f}%",
            )
        console.print(table)
        console.print(f"\n[bold cyan]TWR cumulé      :[/] {calculer_twr():+.2f}%")
        console.print(f"[bold cyan]Capital versé   :[/] {CAPITAL_INVESTI:,.2f} €")
        console.print(f"[bold cyan]Valeur actuelle :[/] {VALEUR_ACTUELLE_TOTALE:,.2f} €")
        console.print(f"[bold cyan]Plus-value      :[/] [{'green' if pv_totale >= 0 else 'red'}]{pv_totale:+,.2f} €[/]")
    else:
        rows = [
            [l["nom"][:25], l["quantite"], f"{l['pru']:.2f}", f"{l['cours_actuel']:.2f}",
             f"{l['valeur_actuelle']:,.2f}", f"{l['cout_total']:,.2f}",
             f"{l['pv_latente']:+,.2f}", f"{l['rendement_pct']:+.2f}%", f"{l['poids_pct']:.1f}%"]
            for l in lignes_calculees
        ]
        headers = ["Actif", "Qté", "PRU", "Cours", "Valeur", "Coût", "+/-", "Rdt%", "Poids"]
        if TABULATE:
            print(tabulate(rows, headers=headers, tablefmt="rounded_outline"))
        else:
            print("\t".join(headers))
            for r in rows:
                print("\t".join(str(x) for x in r))
        print(f"\nTWR : {calculer_twr():+.2f}% | {CAPITAL_INVESTI:,.2f} € → {VALEUR_ACTUELLE_TOTALE:,.2f} €")


def graphique_pv_barres(lignes_calculees: list):
    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    noms = [l["nom"].replace("Amundi PEA ", "").replace(" ETF ACC", "").replace(" ETF", "") for l in lignes_calculees]
    pvs = [l["pv_latente"] for l in lignes_calculees]
    couleurs = [PALETTE_VERT if v >= 0 else PALETTE_ROUGE for v in pvs]

    bars = ax.barh(noms, pvs, color=couleurs, edgecolor="white", height=0.55)
    for bar, val in zip(bars, pvs):
        xpos = val + 1 if val >= 0 else val - 1
        ha = "left" if val >= 0 else "right"
        ax.text(xpos, bar.get_y() + bar.get_height() / 2, f"{val:+.2f} €",
                va="center", ha=ha, fontsize=10, fontweight="bold",
                color=PALETTE_VERT if val >= 0 else PALETTE_ROUGE)

    ax.axvline(0, color="black", linewidth=0.8)
    pv_tot = sum(pvs)
    ax.set_title(f"Plus-values latentes par ligne — Total : {pv_tot:+.2f} €", fontsize=13, fontweight="bold", pad=12)
    ax.legend(handles=[
        mpatches.Patch(color=PALETTE_VERT, label="Gain"),
        mpatches.Patch(color=PALETTE_ROUGE, label="Perte"),
    ], loc="lower right", frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    return fig


def graphique_camembert(lignes_calculees: list):
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    fig.patch.set_facecolor("white")
    noms = [l["nom"].replace("Amundi PEA ", "").replace(" ETF ACC", "").replace(" ETF", "") for l in lignes_calculees]
    kw = dict(autopct="%1.1f%%", colors=COULEURS_LIGNES, startangle=140,
              wedgeprops={"edgecolor": "white", "linewidth": 1.5}, pctdistance=0.75)

    _, _, at1 = axes[0].pie([l["valeur_actuelle"] for l in lignes_calculees], labels=noms, **kw)
    for t in at1:
        t.set_fontsize(9); t.set_fontweight("bold")
    axes[0].set_title("Répartition par valeur actuelle", fontsize=12, fontweight="bold")

    _, _, at2 = axes[1].pie([l["cout_total"] for l in lignes_calculees], labels=noms, **kw)
    for t in at2:
        t.set_fontsize(9); t.set_fontweight("bold")
    axes[1].set_title("Répartition par coût d'achat", fontsize=12, fontweight="bold")

    fig.suptitle("Composition du portefeuille PEA", fontsize=14, fontweight="bold", y=1.01)
    plt.tight_layout()
    return fig


def run(show: bool = True) -> list:
    lignes_calculees = [calculer_metriques_ligne(l) for l in PORTEFEUILLE]
    afficher_tableau_console(lignes_calculees)
    figs = [graphique_pv_barres(lignes_calculees), graphique_camembert(lignes_calculees)]
    if show:
        plt.show()
    return figs


if __name__ == "__main__":
    run()
