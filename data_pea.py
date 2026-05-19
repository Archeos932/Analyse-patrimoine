import json
import sys
from datetime import date
from pathlib import Path

_CONFIG_PATH = Path(__file__).parent / "portfolio.json"


def _charger_config() -> dict:
    if not _CONFIG_PATH.exists():
        print(f"\n[ERREUR] {_CONFIG_PATH} introuvable — lancez : python config_wizard.py\n")
        sys.exit(1)
    try:
        with open(_CONFIG_PATH, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        print(f"\n[ERREUR] portfolio.json corrompu : {e}\n")
        sys.exit(1)


_cfg = _charger_config()

PORTEFEUILLE: list[dict] = _cfg["portefeuille"]["lignes"]
CAPITAL_INVESTI: float = _cfg["portefeuille"]["capital_investi"]
DATE_REFERENCE = date.fromisoformat(_cfg["portefeuille"].get("date_reference", str(date.today())))
VALEUR_ACTUELLE_TOTALE: float = sum(l["valeur_actuelle"] for l in PORTEFEUILLE)

_u = _cfg.get("utilisateur", {})
AGE_ACTUEL: int = _u.get("age", 18)
AGE_RETRAITE: int = _u.get("age_retraite", 60)
NOM_UTILISATEUR: str = _u.get("nom", "")

_p = _cfg.get("parametres", {})
PARAMETRES: dict = {
    "versement_mensuel_defaut": _p.get("versement_mensuel", 100),
    "taux_sans_risque":         _p.get("taux_sans_risque", 0.035),
    "horizon_annees":           AGE_RETRAITE - AGE_ACTUEL,
    "plafond_pea":              _p.get("plafond_pea", 150_000),
    "age_actuel":               AGE_ACTUEL,
    "taux_scenarios":           _p.get("taux_scenarios", {
        "pessimiste": 0.04,
        "neutre":     0.07,
        "optimiste":  0.10,
    }),
}

SEUIL_CONCENTRATION: float = _p.get("seuil_concentration", 0.65)

_poids_raw = _cfg.get("poids_cibles", {})
POIDS_CIBLES: dict = _poids_raw if _poids_raw else {
    l["ticker"]: round(1 / len(PORTEFEUILLE), 4) for l in PORTEFEUILLE
}

TICKERS: list[str] = [l["ticker"] for l in PORTEFEUILLE]


def _nom_court(l: dict) -> str:
    mots = l["nom"].split(" ")
    if l["type"] == "action":
        return " ".join(mots[:2]) if len(mots) >= 2 else mots[0]
    return f"ETF {l['zone_geo']}"


NOMS_COURTS: dict = {l["ticker"]: _nom_court(l) for l in PORTEFEUILLE}
