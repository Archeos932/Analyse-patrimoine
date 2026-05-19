import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

try:
    import yfinance as yf
except ImportError:
    print("yfinance manquant — pip install yfinance")
    sys.exit(1)

try:
    from rich.console import Console
    from rich.table import Table
    from rich import box
    RICH = True
except ImportError:
    RICH = False

from data_pea import PORTEFEUILLE, VALEUR_ACTUELLE_TOTALE, PARAMETRES

console = Console() if RICH else None
TAUX_SANS_RISQUE_JOURNALIER = PARAMETRES["taux_sans_risque"] / 252
TRADING_DAYS = 252
PALETTE = ["#3498db", "#e67e22", "#9b59b6", "#1abc9c", "#e74c3c"]


def telecharger_prix(periode: str = "1y") -> pd.DataFrame:
    tickers = [l["ticker"] for l in PORTEFEUILLE]
    noms = {l["ticker"]: l["nom"].replace("Amundi PEA ", "").replace(" ETF ACC", "").replace(" ETF", "")[:20]
            for l in PORTEFEUILLE}
    try:
        data = yf.download(tickers, period=periode, auto_adjust=True, progress=False)["Close"]
        if isinstance(data, pd.Series):
            data = data.to_frame(name=tickers[0])
        data = data.rename(columns=noms)
        return data.ffill().dropna(how="all")
    except Exception as e:
        print(f"Erreur téléchargement yfinance : {e}")
        return pd.DataFrame()


def calculer_rendements(prix: pd.DataFrame) -> pd.DataFrame:
    return prix.pct_change().dropna()


def volatilite_annualisee(rendements: pd.DataFrame) -> pd.Series:
    return rendements.std() * np.sqrt(TRADING_DAYS)


def rendement_annualise(rendements: pd.DataFrame) -> pd.Series:
    return (1 + rendements.mean()) ** TRADING_DAYS - 1


def volatilite_portefeuille(rendements: pd.DataFrame, poids: np.ndarray) -> float:
    cov = rendements.cov() * TRADING_DAYS
    return np.sqrt(max(float(poids @ cov.values @ poids), 0))


def maximum_drawdown(prix: pd.DataFrame, poids: np.ndarray) -> float:
    prix_aligned = prix.dropna()
    prix_norm = prix_aligned / prix_aligned.iloc[0]
    valeur = (prix_norm * pd.Series(poids, index=prix_aligned.columns)).sum(axis=1)
    drawdown = (valeur - valeur.cummax()) / valeur.cummax()
    return float(drawdown.min())


def ratio_sharpe(rdt_annuel: float, vol_annuelle: float) -> float:
    if vol_annuelle == 0:
        return 0.0
    return (rdt_annuel - PARAMETRES["taux_sans_risque"]) / vol_annuelle


def ratio_sortino(rendements_ptf: pd.Series) -> float:
    excess = rendements_ptf - TAUX_SANS_RISQUE_JOURNALIER
    downside = excess[excess < 0].std() * np.sqrt(TRADING_DAYS)
    rdt_ann = (1 + rendements_ptf.mean()) ** TRADING_DAYS - 1
    if downside == 0:
        return 0.0
    return (rdt_ann - PARAMETRES["taux_sans_risque"]) / downside


def value_at_risk(rendements_ptf: pd.Series, niveau: float = 0.95) -> dict:
    q = float(np.percentile(rendements_ptf, (1 - niveau) * 100))
    return {
        "var_1j_pct": abs(q) * 100,
        "var_1j_eur": abs(q * VALEUR_ACTUELLE_TOTALE),
        "var_1m_eur": abs(q * np.sqrt(21) * VALEUR_ACTUELLE_TOTALE),
    }


def poids_actuels() -> np.ndarray:
    valeurs = np.array([l["valeur_actuelle"] for l in PORTEFEUILLE])
    return valeurs / valeurs.sum()


def afficher_metriques(vol_lignes, vol_ptf, mdd, sharpe, sortino, var, rdt_lignes):
    if RICH:
        table = Table(title="Métriques de risque par ligne", box=box.ROUNDED)
        table.add_column("Actif", style="bold")
        table.add_column("Rdt annualisé", justify="right")
        table.add_column("Volatilité annualisée", justify="right")
        for nom in vol_lignes.index:
            rdt = rdt_lignes.get(nom, float("nan"))
            rdt_str = f"{rdt*100:+.2f}%" if not np.isnan(rdt) else "N/A"
            table.add_row(nom[:30], rdt_str, f"{vol_lignes[nom]*100:.2f}%")
        console.print(table)
        console.print(f"\n[bold cyan]Volatilité portefeuille :[/] {vol_ptf*100:.2f}%")
        console.print(f"[bold cyan]Maximum Drawdown (1 an) :[/] [red]{mdd*100:.2f}%[/red]")
        console.print(f"[bold cyan]Ratio de Sharpe         :[/] {sharpe:.3f}")
        console.print(f"[bold cyan]Ratio de Sortino        :[/] {sortino:.3f}")
        console.print(f"[bold cyan]VaR 95% à 1 jour        :[/] [red]{var['var_1j_eur']:.2f} €[/red] ([dim]{var['var_1j_pct']:.2f}%[/dim])")
        console.print(f"[bold cyan]VaR 95% à 1 mois        :[/] [red]{var['var_1m_eur']:.2f} €[/red]")
    else:
        for nom in vol_lignes.index:
            rdt = rdt_lignes.get(nom, float("nan"))
            print(f"  {nom:<30} Rdt: {rdt*100:+.2f}% | Vol: {vol_lignes[nom]*100:.2f}%")
        print(f"\nVolatilité ptf : {vol_ptf*100:.2f}% | MDD : {mdd*100:.2f}% | Sharpe : {sharpe:.3f} | Sortino : {sortino:.3f}")
        print(f"VaR 95% 1j : {var['var_1j_eur']:.2f} € | VaR 95% 1m : {var['var_1m_eur']:.2f} €")


def graphique_volatilite(vol_lignes: pd.Series, vol_ptf: float, rdt_lignes: pd.Series):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.patch.set_facecolor("white")

    ax = axes[0]
    ax.set_facecolor("white")
    noms = list(vol_lignes.index)
    vols = [v * 100 for v in vol_lignes.values]
    bars = ax.bar(range(len(noms)), vols, color=PALETTE[:len(noms)], edgecolor="white", width=0.6)
    ax.axhline(vol_ptf * 100, color="black", linestyle="--", linewidth=1.2, label=f"Ptf : {vol_ptf*100:.1f}%")
    ax.set_xticks(range(len(noms)))
    ax.set_xticklabels(noms, rotation=20, ha="right", fontsize=9)
    ax.set_ylabel("Volatilité annualisée (%)")
    ax.set_title("Volatilité annualisée par ligne", fontweight="bold")
    ax.legend(frameon=False)
    for bar, v in zip(bars, vols):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3,
                f"{v:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax2 = axes[1]
    ax2.set_facecolor("white")
    rdts = [rdt_lignes.get(n, 0) * 100 for n in noms]
    poids = poids_actuels()
    for i, (nom, vol, rdt) in enumerate(zip(noms, vols, rdts)):
        ax2.scatter(vol, rdt, s=poids[i] * 3000, color=PALETTE[i], alpha=0.85, edgecolors="white", linewidths=1.5, zorder=3)
        ax2.annotate(nom[:15], (vol, rdt), textcoords="offset points", xytext=(8, 3), fontsize=8)
    ax2.axhline(PARAMETRES["taux_sans_risque"] * 100, color="gray", linestyle=":", linewidth=1, label="Taux sans risque")
    ax2.set_xlabel("Volatilité annualisée (%)")
    ax2.set_ylabel("Rendement annualisé (%)")
    ax2.set_title("Rendement vs Risque (taille ∝ poids)", fontweight="bold")
    ax2.legend(frameon=False)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    plt.tight_layout()
    return fig


def run(show: bool = True):
    if RICH:
        console.print("[dim]Téléchargement des données historiques (1 an)...[/dim]")
    else:
        print("Téléchargement des données historiques (1 an)...")

    prix = telecharger_prix("1y")
    if prix.empty:
        print("Impossible de récupérer les données.")
        return []

    rendements = calculer_rendements(prix)
    col_ordre = list(prix.columns)
    noms_map = {l["nom"].replace("Amundi PEA ", "").replace(" ETF ACC", "").replace(" ETF", "")[:20]: l
                for l in PORTEFEUILLE}
    valeurs_alignees = np.array([noms_map.get(c, {}).get("valeur_actuelle", 0) for c in col_ordre])
    poids_alignes = valeurs_alignees / valeurs_alignees.sum() if valeurs_alignees.sum() > 0 else np.ones(len(col_ordre)) / len(col_ordre)

    vol_lignes = volatilite_annualisee(rendements)
    rdt_lignes = rendement_annualise(rendements)
    vol_ptf = volatilite_portefeuille(rendements, poids_alignes)
    mdd = maximum_drawdown(prix, poids_alignes)
    rdt_ptf = (rendements * poids_alignes).sum(axis=1)
    rdt_ann_ptf = float((1 + rdt_ptf.mean()) ** TRADING_DAYS - 1)
    sharpe = ratio_sharpe(rdt_ann_ptf, vol_ptf)
    sortino = ratio_sortino(rdt_ptf)
    var = value_at_risk(rdt_ptf)

    afficher_metriques(vol_lignes, vol_ptf, mdd, sharpe, sortino, var, rdt_lignes)
    figs = [graphique_volatilite(vol_lignes, vol_ptf, rdt_lignes)]
    if show:
        plt.show()
    return figs


if __name__ == "__main__":
    run()
