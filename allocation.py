import numpy as np
import matplotlib.pyplot as plt

try:
    from rich.console import Console
    from rich.table import Table
    from rich import box
    RICH = True
except ImportError:
    RICH = False

from data_pea import PORTEFEUILLE, VALEUR_ACTUELLE_TOTALE, POIDS_CIBLES, SEUIL_CONCENTRATION

console = Console() if RICH else None
COULEURS = ["#3498db", "#e67e22", "#9b59b6", "#1abc9c", "#e74c3c"]
COULEURS_GEO = {"États-Unis": "#3498db", "Europe": "#2ecc71", "Asie Émergente": "#e67e22",
                "France": "#e74c3c", "Monde": "#9b59b6", "Japon": "#1abc9c", "Royaume-Uni": "#f39c12"}


def calculer_poids_actuels() -> dict:
    return {l["ticker"]: l["valeur_actuelle"] / VALEUR_ACTUELLE_TOTALE for l in PORTEFEUILLE}


def herfindahl_hirschman(poids: dict) -> float:
    return sum(v ** 2 for v in poids.values()) * 10_000


def exposition_geographique() -> dict:
    geo = {}
    for l in PORTEFEUILLE:
        geo[l["zone_geo"]] = geo.get(l["zone_geo"], 0) + l["valeur_actuelle"]
    total = sum(geo.values())
    return {k: v / total for k, v in geo.items()}


def exposition_type() -> dict:
    types = {}
    for l in PORTEFEUILLE:
        types[l["type"]] = types.get(l["type"], 0) + l["valeur_actuelle"]
    total = sum(types.values())
    return {k: v / total for k, v in types.items()}


def afficher_console(poids_act: dict, hhi: float, geo: dict, types_: dict):
    if RICH:
        table = Table(title="Allocation du portefeuille", box=box.ROUNDED)
        table.add_column("Actif", style="bold")
        table.add_column("Poids actuel %", justify="right")
        table.add_column("Poids cible %", justify="right")
        table.add_column("Écart (pp)", justify="right")
        for l in PORTEFEUILLE:
            tk = l["ticker"]
            act = poids_act[tk] * 100
            cible = POIDS_CIBLES.get(tk, 0) * 100
            ecart = act - cible
            couleur = "yellow" if abs(ecart) > 5 else "white"
            table.add_row(l["nom"][:35], f"{act:.1f}%", f"{cible:.1f}%", f"[{couleur}]{ecart:+.1f}pp[/{couleur}]")
        console.print(table)

        hhi_interp = "Très concentré" if hhi > 2500 else "Modérément concentré" if hhi > 1500 else "Bien diversifié"
        console.print(f"\n[bold cyan]Indice HHI :[/] {hhi:.0f} pts — {hhi_interp}")
        console.print("\n[bold]Exposition géographique :[/]")
        for zone, pct in sorted(geo.items(), key=lambda x: -x[1]):
            console.print(f"  {zone:<20} {pct*100:.1f}%")
        console.print("\n[bold]Exposition par type :[/]")
        for t, pct in sorted(types_.items(), key=lambda x: -x[1]):
            console.print(f"  {t:<20} {pct*100:.1f}%")

        alertes = [(tk, next(l["nom"] for l in PORTEFEUILLE if l["ticker"] == tk), p)
                   for tk, p in poids_act.items() if p > SEUIL_CONCENTRATION]
        if alertes:
            console.print("\n[bold red]Alertes concentration :[/bold red]")
            for tk, nom, p in alertes:
                console.print(f"  [red]⚠  {nom} ({tk}) : {p*100:.1f}% (seuil {SEUIL_CONCENTRATION*100:.0f}%)[/red]")
        else:
            console.print(f"\n[green]✓ Aucun actif ne dépasse {SEUIL_CONCENTRATION*100:.0f}%[/green]")

        console.print("\n[bold]Suggestions de rééquilibrage :[/]")
        for l in PORTEFEUILLE:
            tk = l["ticker"]
            ecart_eur = (POIDS_CIBLES.get(tk, 0) - poids_act[tk]) * VALEUR_ACTUELLE_TOTALE
            if abs(ecart_eur) > 20:
                action = "Augmenter" if ecart_eur > 0 else "Réduire"
                couleur = "green" if ecart_eur > 0 else "yellow"
                console.print(f"  [{couleur}]{action} {l['nom'][:30]} de {abs(ecart_eur):.0f} €[/{couleur}]")
    else:
        for l in PORTEFEUILLE:
            tk = l["ticker"]
            act = poids_act[tk] * 100
            cible = POIDS_CIBLES.get(tk, 0) * 100
            print(f"  {l['nom'][:30]:<32} actuel: {act:.1f}%  cible: {cible:.1f}%  écart: {act-cible:+.1f}pp")
        print(f"\nHHI : {hhi:.0f} pts")


def graphique_barres(poids_act: dict):
    fig, ax = plt.subplots(figsize=(11, 5))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    tickers = [l["ticker"] for l in PORTEFEUILLE]
    noms = [l["nom"].replace("Amundi PEA ", "").replace(" ETF ACC", "").replace(" ETF", "")[:22] for l in PORTEFEUILLE]
    x = np.arange(len(tickers))
    width = 0.35
    acts = [poids_act[tk] * 100 for tk in tickers]
    cibles = [POIDS_CIBLES.get(tk, 0) * 100 for tk in tickers]
    bars1 = ax.bar(x - width / 2, acts, width, label="Poids actuel", color="#3498db", alpha=0.85, edgecolor="white")
    bars2 = ax.bar(x + width / 2, cibles, width, label="Poids cible", color="#2ecc71", alpha=0.85, edgecolor="white")
    for bar in bars1 + bars2:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3,
                f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=8)
    ax.axhline(SEUIL_CONCENTRATION * 100, color="red", linestyle="--", linewidth=1,
               label=f"Seuil ({SEUIL_CONCENTRATION*100:.0f}%)")
    ax.set_xticks(x)
    ax.set_xticklabels(noms, rotation=20, ha="right", fontsize=9)
    ax.set_ylabel("Poids (%)")
    ax.set_title("Poids actuel vs poids cible", fontsize=13, fontweight="bold")
    ax.legend(frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    return fig


def graphique_geo_et_type(geo: dict, types_: dict):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    fig.patch.set_facecolor("white")
    kw = dict(startangle=140, wedgeprops={"edgecolor": "white", "linewidth": 1.5}, autopct="%1.1f%%")
    zones = list(geo.keys())
    axes[0].pie([geo[z] for z in zones], labels=zones,
                colors=[COULEURS_GEO.get(z, "#95a5a6") for z in zones], **kw)
    axes[0].set_title("Exposition géographique", fontsize=12, fontweight="bold")
    t_labels = list(types_.keys())
    axes[1].pie([types_[t] for t in t_labels], labels=t_labels,
                colors=["#3498db", "#e74c3c", "#9b59b6"][:len(t_labels)], **kw)
    axes[1].set_title("ETF vs Actions individuelles", fontsize=12, fontweight="bold")
    plt.tight_layout()
    return fig


def run(show: bool = True):
    poids_act = calculer_poids_actuels()
    hhi = herfindahl_hirschman(poids_act)
    geo = exposition_geographique()
    types_ = exposition_type()
    afficher_console(poids_act, hhi, geo, types_)
    figs = [graphique_barres(poids_act), graphique_geo_et_type(geo, types_)]
    if show:
        plt.show()
    return figs


if __name__ == "__main__":
    run()
