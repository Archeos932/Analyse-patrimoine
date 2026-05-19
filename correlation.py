import sys
import itertools
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

try:
    import seaborn as sns
    SEABORN = True
except ImportError:
    SEABORN = False

try:
    import yfinance as yf
except ImportError:
    print("yfinance manquant — pip install yfinance")
    sys.exit(1)

try:
    from rich.console import Console
    from rich import box
    from rich.table import Table
    RICH = True
except ImportError:
    RICH = False

from data_pea import PORTEFEUILLE

console = Console() if RICH else None
SEUIL_REDONDANCE = 0.70
SEUIL_DIVERSIFICATION = 0.20
FENETRE_ROLLING = 60
PALETTE = ["#3498db", "#e67e22", "#9b59b6", "#1abc9c", "#e74c3c"]


def telecharger_et_preparer(periode: str = "1y") -> pd.DataFrame:
    tickers = [l["ticker"] for l in PORTEFEUILLE]
    noms = {l["ticker"]: l["nom"].replace("Amundi PEA ", "").replace(" ETF ACC", "").replace(" ETF", "")[:20]
            for l in PORTEFEUILLE}
    try:
        data = yf.download(tickers, period=periode, auto_adjust=True, progress=False)["Close"]
        if isinstance(data, pd.Series):
            data = data.to_frame(name=tickers[0])
        data = data.rename(columns=noms).ffill().dropna()
        return data.pct_change().dropna()
    except Exception as e:
        print(f"Erreur yfinance : {e}")
        return pd.DataFrame()


def interpreter_correlations(corr: pd.DataFrame):
    paires_redondantes, paires_diversifiees = [], []
    for a, b in itertools.combinations(corr.columns, 2):
        val = corr.loc[a, b]
        if val > SEUIL_REDONDANCE:
            paires_redondantes.append((a, b, val))
        elif val < SEUIL_DIVERSIFICATION:
            paires_diversifiees.append((a, b, val))

    if RICH:
        if paires_redondantes:
            console.print(f"\n[bold yellow]Paires redondantes (> {SEUIL_REDONDANCE}) :[/bold yellow]")
            for a, b, val in sorted(paires_redondantes, key=lambda x: -x[2]):
                console.print(f"  [yellow]⚠  {a[:20]} ↔ {b[:20]} : {val:.3f}[/yellow]")
        else:
            console.print(f"\n[green]Aucune paire redondante (seuil {SEUIL_REDONDANCE})[/green]")
        if paires_diversifiees:
            console.print(f"\n[bold green]Bonnes diversifications (< {SEUIL_DIVERSIFICATION}) :[/bold green]")
            for a, b, val in sorted(paires_diversifiees, key=lambda x: x[2]):
                console.print(f"  [green]✓  {a[:20]} ↔ {b[:20]} : {val:.3f}[/green]")
        else:
            console.print(f"\n[dim]Aucune paire sous le seuil {SEUIL_DIVERSIFICATION}[/dim]")
    else:
        for a, b, val in paires_redondantes:
            print(f"  ⚠  {a} ↔ {b} : {val:.3f}")
        for a, b, val in paires_diversifiees:
            print(f"  ✓  {a} ↔ {b} : {val:.3f}")


def graphique_heatmap(corr: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(8, 6))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    if SEABORN:
        sns.heatmap(corr, ax=ax, annot=True, fmt=".2f",
                    cmap=sns.diverging_palette(220, 10, as_cmap=True),
                    center=0, vmin=-1, vmax=1, square=True,
                    linewidths=0.5, linecolor="white",
                    cbar_kws={"shrink": 0.8}, annot_kws={"size": 9, "weight": "bold"})
    else:
        im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto")
        plt.colorbar(im, ax=ax, shrink=0.8)
        for i in range(len(corr)):
            for j in range(len(corr.columns)):
                ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=9)
        ax.set_xticks(range(len(corr.columns)))
        ax.set_xticklabels(corr.columns, rotation=30, ha="right")
        ax.set_yticks(range(len(corr.index)))
        ax.set_yticklabels(corr.index)
    ax.set_title("Matrice de corrélation de Pearson (1 an)", fontsize=13, fontweight="bold", pad=12)
    plt.tight_layout()
    return fig


def graphique_rolling(rendements: pd.DataFrame):
    paires = list(itertools.combinations(rendements.columns, 2))
    fig, axes = plt.subplots(len(paires), 1, figsize=(12, 3 * len(paires)), sharex=True)
    if len(paires) == 1:
        axes = [axes]
    fig.patch.set_facecolor("white")

    for ax, (a, b), color in zip(axes, paires, PALETTE * 10):
        rolling_corr = rendements[a].rolling(FENETRE_ROLLING).corr(rendements[b])
        ax.set_facecolor("white")
        ax.plot(rolling_corr.index, rolling_corr, color=color, linewidth=1.3)
        ax.axhline(0, color="black", linewidth=0.6)
        ax.axhline(SEUIL_REDONDANCE, color="orange", linewidth=0.8, linestyle="--", label=f"Redondance ({SEUIL_REDONDANCE})")
        ax.axhline(SEUIL_DIVERSIFICATION, color="green", linewidth=0.8, linestyle="--", label=f"Diversification ({SEUIL_DIVERSIFICATION})")
        ax.set_ylabel("Corrélation", fontsize=9)
        ax.set_title(f"{a[:15]} ↔ {b[:15]}", fontsize=10, fontweight="bold")
        ax.set_ylim(-1.1, 1.1)
        ax.legend(fontsize=7, frameon=False, loc="lower right")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    axes[-1].set_xlabel("Date")
    fig.suptitle(f"Corrélation rolling {FENETRE_ROLLING} jours", fontsize=13, fontweight="bold", y=1.01)
    plt.tight_layout()
    return fig


def run(show: bool = True):
    if RICH:
        console.print("[dim]Téléchargement des données pour corrélation (1 an)...[/dim]")
    else:
        print("Téléchargement des données pour corrélation...")

    rendements = telecharger_et_preparer("1y")
    if rendements.empty:
        print("Données indisponibles.")
        return []

    corr = rendements.corr()

    if RICH:
        console.print("\n[bold]Matrice de corrélation de Pearson :[/bold]")
        table = Table(box=box.SIMPLE)
        table.add_column("")
        for c in corr.columns:
            table.add_column(c[:15], justify="right")
        for idx, row in corr.iterrows():
            cells = [str(idx)[:15]]
            for val in row:
                color = "green" if val < SEUIL_DIVERSIFICATION and val < 0.99 else (
                    "yellow" if val > SEUIL_REDONDANCE and val < 0.99 else "white")
                cells.append(f"[{color}]{val:.2f}[/{color}]")
            table.add_row(*cells)
        console.print(table)
    else:
        print(corr.round(2).to_string())

    interpreter_correlations(corr)

    figs = [graphique_heatmap(corr)]
    if len(rendements) >= FENETRE_ROLLING + 5:
        figs.append(graphique_rolling(rendements))
    if show:
        plt.show()
    return figs


if __name__ == "__main__":
    run()
