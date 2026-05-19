import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

try:
    import yfinance as yf
    YFINANCE = True
except ImportError:
    YFINANCE = False

try:
    from rich.console import Console
    from rich.table import Table
    from rich import box
    RICH = True
except ImportError:
    RICH = False

from data_pea import PORTEFEUILLE, VALEUR_ACTUELLE_TOTALE, CAPITAL_INVESTI, PARAMETRES

console = Console() if RICH else None

N_SIMULATIONS = 1_000
HORIZON_ANNEES = PARAMETRES["horizon_annees"]
VERSEMENT_MENSUEL = PARAMETRES["versement_mensuel_defaut"]
PLAFOND_PEA = PARAMETRES["plafond_pea"]
SEUILS = [50_000, 100_000, 500_000, 1_000_000]
MU_ANNUEL_FALLBACK = 0.07
SIGMA_ANNUEL_FALLBACK = 0.15


def obtenir_parametres_historiques() -> tuple:
    if not YFINANCE:
        return MU_ANNUEL_FALLBACK, SIGMA_ANNUEL_FALLBACK

    tickers = [l["ticker"] for l in PORTEFEUILLE]
    try:
        data = yf.download(tickers, period="3y", auto_adjust=True, progress=False)["Close"]
        if isinstance(data, pd.Series):
            data = data.to_frame(name=tickers[0])
        data = data.ffill().dropna()
        rendements = data.pct_change().dropna()
        valeurs = np.array([l["valeur_actuelle"] for l in PORTEFEUILLE])
        poids = valeurs / valeurs.sum()
        noms_map = {l["ticker"]: l["nom"].replace("Amundi PEA ", "").replace(" ETF ACC", "").replace(" ETF", "")[:20]
                    for l in PORTEFEUILLE}
        ticker_to_col = {v: k for k, v in noms_map.items()}
        cols = list(data.columns)
        poids_alignes = []
        for c in cols:
            tk = ticker_to_col.get(c)
            idx = next((i for i, l in enumerate(PORTEFEUILLE) if l["ticker"] == tk), None) if tk else None
            poids_alignes.append(poids[idx] if idx is not None else 0)
        poids_alignes = np.array(poids_alignes)
        s = poids_alignes.sum()
        poids_alignes = poids_alignes / s if s > 0 else np.ones(len(cols)) / len(cols)
        rdt_ptf = (rendements * poids_alignes).sum(axis=1)
        mu_annuel = (1 + float(rdt_ptf.mean())) ** 252 - 1
        sigma_annuel = float(rdt_ptf.std()) * np.sqrt(252)
        return mu_annuel, sigma_annuel
    except Exception as e:
        if RICH:
            console.print(f"[yellow]Fallback paramètres : {e}[/yellow]")
        return MU_ANNUEL_FALLBACK, SIGMA_ANNUEL_FALLBACK


def simuler_trajectoires(mu_annuel, sigma_annuel, valeur_initiale,
                         n_simulations=N_SIMULATIONS, horizon_annees=HORIZON_ANNEES,
                         versement_mensuel=VERSEMENT_MENSUEL):
    mu_jour = np.log(1 + mu_annuel) / 252
    sigma_jour = sigma_annuel / np.sqrt(252)
    mu_ln = mu_jour - 0.5 * sigma_jour ** 2
    n_jours_par_mois = 21

    trajectoires = np.zeros((n_simulations, horizon_annees + 1))
    trajectoires[:, 0] = valeur_initiale
    total_verse = np.full(n_simulations, CAPITAL_INVESTI)
    rng = np.random.default_rng(42)

    for annee in range(1, horizon_annees + 1):
        valeur = trajectoires[:, annee - 1].copy()
        for _ in range(12):
            peut_verser = total_verse < PLAFOND_PEA
            versement = np.where(peut_verser, np.minimum(versement_mensuel, PLAFOND_PEA - total_verse), 0)
            valeur += versement
            total_verse = np.minimum(total_verse + versement, PLAFOND_PEA)
            chocs = rng.normal(mu_ln * n_jours_par_mois, sigma_jour * np.sqrt(n_jours_par_mois), n_simulations)
            valeur *= np.exp(chocs)
        trajectoires[:, annee] = valeur

    return trajectoires


def probabilites_seuils(trajectoires: np.ndarray, seuils: list) -> dict:
    valeurs_finales = trajectoires[:, -1]
    return {s: float((valeurs_finales >= s).mean()) * 100 for s in seuils}


def afficher_resultats(mu_annuel, sigma_annuel, trajectoires, proba):
    valeurs_finales = trajectoires[:, -1]
    mediane = np.median(valeurs_finales)
    p10 = np.percentile(valeurs_finales, 10)
    p90 = np.percentile(valeurs_finales, 90)

    if RICH:
        console.print(f"\n[bold cyan]Paramètres :[/bold cyan] μ={mu_annuel*100:+.2f}%  σ={sigma_annuel*100:.2f}%  n={N_SIMULATIONS:,}")
        console.print(f"\n[bold]Résultats à {HORIZON_ANNEES} ans :[/bold]")
        console.print(f"  Médiane : [cyan]{mediane:,.0f} €[/cyan]")
        console.print(f"  Intervalle 80% : [{p10:,.0f} € — {p90:,.0f} €]")
        table = Table(title="Probabilités d'atteindre les seuils", box=box.ROUNDED)
        table.add_column("Seuil", justify="right", style="bold")
        table.add_column("Probabilité", justify="right")
        table.add_column("Simulations", justify="right")
        for seuil, prob in proba.items():
            nb = int(prob / 100 * N_SIMULATIONS)
            c = "green" if prob >= 50 else ("yellow" if prob >= 20 else "red")
            table.add_row(f"{seuil/1000:.0f}k€", f"[{c}]{prob:.1f}%[/{c}]", f"{nb}/{N_SIMULATIONS}")
        console.print(table)
    else:
        print(f"μ={mu_annuel*100:+.2f}%  σ={sigma_annuel*100:.2f}%")
        print(f"Médiane : {mediane:,.0f} €  |  P10-P90 : [{p10:,.0f} — {p90:,.0f}]")
        for seuil, prob in proba.items():
            print(f"  {seuil/1000:.0f}k€ : {prob:.1f}%")


def graphique_monte_carlo(trajectoires, mu_annuel, sigma_annuel):
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    fig.patch.set_facecolor("white")
    annees = np.arange(HORIZON_ANNEES + 1)

    ax = axes[0]
    ax.set_facecolor("white")
    idx = np.random.choice(N_SIMULATIONS, min(200, N_SIMULATIONS), replace=False)
    for i in idx:
        ax.plot(annees, trajectoires[i] / 1000, color="lightgray", linewidth=0.4, alpha=0.6, zorder=1)

    mediane = np.median(trajectoires, axis=0)
    p10 = np.percentile(trajectoires, 10, axis=0)
    p90 = np.percentile(trajectoires, 90, axis=0)

    ax.fill_between(annees, p10 / 1000, p90 / 1000, alpha=0.15, color="#3498db", label="Intervalle 80%", zorder=2)
    ax.plot(annees, p10 / 1000, color="#e74c3c", linewidth=1.5, label="P10", zorder=3)
    ax.plot(annees, p90 / 1000, color="#2ecc71", linewidth=1.5, label="P90", zorder=3)
    ax.plot(annees, mediane / 1000, color="#3498db", linewidth=2.5, label="Médiane", zorder=4)

    for seuil in SEUILS:
        ax.axhline(seuil / 1000, color="black", linestyle=":", linewidth=0.7, alpha=0.4)
        ax.text(0.5, seuil / 1000 + 5, f"{seuil//1000}k€", fontsize=7, alpha=0.5)

    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}k€"))
    ax.set_xlabel("Années")
    ax.set_ylabel("Valeur du portefeuille")
    ax.set_title(
        f"Monte Carlo — {N_SIMULATIONS} trajectoires sur {HORIZON_ANNEES} ans\n"
        f"μ={mu_annuel*100:.1f}%, σ={sigma_annuel*100:.1f}%, {VERSEMENT_MENSUEL}€/mois",
        fontsize=11, fontweight="bold",
    )
    ax.legend(frameon=False, fontsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax2 = axes[1]
    ax2.set_facecolor("white")
    vf = trajectoires[:, -1] / 1000
    ax2.hist(vf, bins=60, color="#3498db", alpha=0.75, edgecolor="white", linewidth=0.3)
    ax2.axvline(np.median(vf), color="#e74c3c", linewidth=2, label=f"Médiane : {np.median(vf):.0f}k€")
    ax2.axvline(np.percentile(vf, 10), color="orange", linewidth=1.5, linestyle="--", label=f"P10 : {np.percentile(vf, 10):.0f}k€")
    ax2.axvline(np.percentile(vf, 90), color="green", linewidth=1.5, linestyle="--", label=f"P90 : {np.percentile(vf, 90):.0f}k€")
    for seuil in SEUILS:
        ax2.axvline(seuil / 1000, color="black", linewidth=0.8, linestyle=":", alpha=0.5)
    ax2.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}k€"))
    ax2.set_xlabel(f"Valeur à {HORIZON_ANNEES} ans")
    ax2.set_ylabel("Nombre de simulations")
    ax2.set_title("Distribution des valeurs finales", fontsize=12, fontweight="bold")
    ax2.legend(frameon=False, fontsize=9)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    plt.tight_layout()
    return fig


def run(show: bool = True):
    if RICH:
        console.print("[dim]Récupération des paramètres historiques pour Monte Carlo...[/dim]")
    mu_annuel, sigma_annuel = obtenir_parametres_historiques()
    if RICH:
        console.print(f"[dim]Simulation de {N_SIMULATIONS} trajectoires sur {HORIZON_ANNEES} ans...[/dim]")
    trajectoires = simuler_trajectoires(mu_annuel, sigma_annuel, VALEUR_ACTUELLE_TOTALE)
    proba = probabilites_seuils(trajectoires, SEUILS)
    afficher_resultats(mu_annuel, sigma_annuel, trajectoires, proba)
    figs = [graphique_monte_carlo(trajectoires, mu_annuel, sigma_annuel)]
    if show:
        plt.show()
    return figs


if __name__ == "__main__":
    run()
