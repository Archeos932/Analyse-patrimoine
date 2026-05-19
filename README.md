# PEA Dashboard

Outil d'analyse de portefeuille PEA en Python  + graphiques matplotlib.

```
python config_wizard.py   # configurer son portefeuille
python dashboard.py       # lancer le dashboard
```

---

## Installation

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Démarrage

1. **Configurer** son portefeuille (une seule fois, puis à chaque mise à jour des cours) :
   ```bash
   python config_wizard.py
   ```
   Remplit `portfolio.json` — l'assistant récupère les cours automatiquement via yfinance.

2. **Lancer** le dashboard :
   ```bash
   python dashboard.py
   ```

3. **Lancer un module directement** ou exporter en PDF :
   ```bash
   python dashboard.py performance
   python dashboard.py pdf rapport.pdf
   ```

---

## Modules

| # | Fichier | Ce que ça fait |
|---|---------|----------------|
| 1 | `performance.py` | Plus-values par ligne, TWR, camembert de répartition |
| 2 | `risk_metrics.py` | Volatilité, Sharpe, Sortino, Max Drawdown, VaR 95% |
| 3 | `correlation.py` | Matrice de Pearson, heatmap, corrélation rolling 60j |
| 4 | `allocation.py` | Poids actuel vs cible, HHI, exposition géo et type |
| 5 | `simulation_dca.py` | Projection DCA sur l'horizon, 3 scénarios, plafond PEA |
| 6 | `monte_carlo.py` | 1 000 trajectoires, probabilités d'atteindre 50k/100k/500k/1M€ |
| 7 | `objectifs.py` | Calcule le versement ou le délai pour atteindre un objectif |

---

## Structure

```
portfolio.json      ← vos données (généré par config_wizard.py)
data_pea.py         ← lit portfolio.json, expose les variables aux modules
config_wizard.py    ← assistant interactif de configuration
dashboard.py        ← menu principal + export PDF
requirements.txt
```

`portfolio.json` est dans `.gitignore` — chaque utilisateur a le sien.
