import json
import sys
from datetime import date
from pathlib import Path

CONFIG_PATH = Path(__file__).parent / "portfolio.json"

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.prompt import Prompt, FloatPrompt, IntPrompt, Confirm
    from rich.rule import Rule
    from rich import box
    RICH = True
except ImportError:
    RICH = False

try:
    import yfinance as yf
    YFINANCE = True
except ImportError:
    YFINANCE = False

console = Console() if RICH else None

ZONES_GEO = ["France", "Europe", "États-Unis", "Asie Émergente", "Monde", "Japon", "Royaume-Uni", "Autre"]
TYPES_ACTIF = ["ETF", "action"]


def titre(texte: str):
    if RICH:
        console.print(Rule(f"[bold cyan]{texte}[/bold cyan]"))
    else:
        print(f"\n{'─'*50}\n  {texte}\n{'─'*50}")


def info(texte: str):
    if RICH:
        console.print(f"[dim]{texte}[/dim]")
    else:
        print(f"  {texte}")


def succes(texte: str):
    if RICH:
        console.print(f"[bold green]{texte}[/bold green]")
    else:
        print(f"✓ {texte}")


def avertissement(texte: str):
    if RICH:
        console.print(f"[yellow]{texte}[/yellow]")
    else:
        print(f"⚠ {texte}")


def ask_str(prompt: str, default: str = "") -> str:
    if RICH:
        return Prompt.ask(prompt, default=default) or default
    val = input(f"{prompt} [{default}] : ").strip()
    return val if val else default


def ask_float(prompt: str, default: float) -> float:
    if RICH:
        return FloatPrompt.ask(prompt, default=default)
    while True:
        try:
            val = input(f"{prompt} [{default}] : ").strip()
            return float(val) if val else default
        except ValueError:
            print("  Entrez un nombre valide.")


def ask_int(prompt: str, default: int) -> int:
    if RICH:
        return IntPrompt.ask(prompt, default=default)
    while True:
        try:
            val = input(f"{prompt} [{default}] : ").strip()
            return int(val) if val else default
        except ValueError:
            print("  Entrez un entier valide.")


def ask_choix(prompt: str, choix: list, default: str = None) -> str:
    options_str = " / ".join(f"[{i+1}] {c}" for i, c in enumerate(choix))
    if RICH:
        console.print(f"  {options_str}")
        defaut_idx = choix.index(default) + 1 if default in choix else 1
        idx = IntPrompt.ask(prompt, default=defaut_idx)
        return choix[max(0, min(idx - 1, len(choix) - 1))]
    print(f"  {options_str}")
    while True:
        try:
            val = input(f"{prompt} (numéro) : ").strip()
            idx = int(val) - 1 if val else (choix.index(default) if default in choix else 0)
            if 0 <= idx < len(choix):
                return choix[idx]
        except (ValueError, IndexError):
            pass
        print("  Choix invalide.")


def ask_bool(prompt: str, default: bool = True) -> bool:
    if RICH:
        return Confirm.ask(prompt, default=default)
    val = input(f"{prompt} [{'O/n' if default else 'o/N'}] : ").strip().lower()
    if val in ("o", "oui", "y", "yes"):
        return True
    if val in ("n", "non", "no"):
        return False
    return default


def fetch_prix(ticker: str) -> float | None:
    if not YFINANCE:
        return None
    try:
        hist = yf.Ticker(ticker).history(period="1d")
        return round(float(hist["Close"].iloc[-1]), 4) if not hist.empty else None
    except Exception:
        return None


def etape_utilisateur(existant: dict) -> dict:
    titre("1 / 5 — Informations personnelles")
    nom = ask_str("Votre prénom (optionnel)", existant.get("nom", ""))
    age = ask_int("Votre âge actuel", existant.get("age", 18))
    age_retraite = ask_int("Âge cible de retraite", existant.get("age_retraite", 60))
    if age_retraite <= age:
        avertissement("Âge retraite corrigé à age+30.")
        age_retraite = age + 30
    return {"nom": nom, "age": age, "age_retraite": age_retraite}


def etape_capital(existant: dict) -> dict:
    titre("2 / 5 — Capital investi")
    info("Montant total versé dans votre PEA depuis l'ouverture.")
    capital = ask_float("Capital total versé (€)", existant.get("capital_investi", 0.0))
    date_ref = ask_str("Date de référence des cours (AAAA-MM-JJ)", existant.get("date_reference", str(date.today())))
    return {"capital_investi": capital, "date_reference": date_ref}


def saisir_ligne(idx: int, existante: dict | None = None) -> dict:
    if RICH:
        console.print(f"\n  [bold]Ligne {idx}[/bold]")
    else:
        print(f"\n  --- Ligne {idx} ---")

    nom = ask_str("  Nom de l'actif", existante.get("nom", "") if existante else "")
    ticker = ask_str("  Ticker yfinance (ex: AI.PA)", existante.get("ticker", "") if existante else "").upper()

    cours_defaut = existante.get("cours_actuel", 0.0) if existante else 0.0
    if ticker and YFINANCE:
        info(f"  Récupération du cours de {ticker}...")
        prix_live = fetch_prix(ticker)
        if prix_live:
            succes(f"  Cours récupéré : {prix_live} €")
            cours_defaut = prix_live
        else:
            avertissement("  Ticker introuvable — entrez le cours manuellement.")

    quantite = ask_int("  Quantité détenue", int(existante.get("quantite", 1)) if existante else 1)
    pru = ask_float("  PRU — prix de revient unitaire (€)", existante.get("pru", 0.0) if existante else 0.0)
    cours_actuel = ask_float("  Cours actuel (€)", cours_defaut)
    valeur_actuelle = round(quantite * cours_actuel, 2)
    info(f"  → Valeur calculée : {quantite} × {cours_actuel} = {valeur_actuelle} €")
    type_actif = ask_choix("  Type", TYPES_ACTIF, existante.get("type", "ETF") if existante else "ETF")
    zone_geo = ask_choix("  Zone géographique", ZONES_GEO, existante.get("zone_geo", "France") if existante else "France")

    return {"nom": nom, "ticker": ticker, "quantite": quantite, "pru": pru,
            "cours_actuel": cours_actuel, "valeur_actuelle": valeur_actuelle,
            "type": type_actif, "zone_geo": zone_geo}


def etape_lignes(existantes: list) -> list:
    titre("3 / 5 — Lignes du portefeuille")
    if existantes:
        info(f"  {len(existantes)} ligne(s) déjà configurée(s).")
        if ask_bool("  Modifier les lignes existantes ?", default=False):
            existantes = []

    if not existantes:
        lignes = []
        while True:
            lignes.append(saisir_ligne(len(lignes) + 1))
            if not ask_bool("  Ajouter une autre ligne ?", default=True):
                break
    else:
        lignes = existantes
        while ask_bool("  Ajouter une nouvelle ligne ?", default=False):
            lignes.append(saisir_ligne(len(lignes) + 1))

    return lignes


def etape_parametres(existant: dict) -> dict:
    titre("4 / 5 — Paramètres de simulation")
    versement = ask_float("Versement mensuel DCA (€)", existant.get("versement_mensuel", 100))
    taux_rf = ask_float("Taux sans risque (décimal, ex: 0.035)", existant.get("taux_sans_risque", 0.035))
    plafond = ask_float("Plafond PEA légal (€)", existant.get("plafond_pea", 150_000))
    info("\n  Taux annuels pour les 3 scénarios :")
    sc = existant.get("taux_scenarios", {"pessimiste": 0.04, "neutre": 0.07, "optimiste": 0.10})
    pess = ask_float("  Pessimiste (%)", sc.get("pessimiste", 0.04) * 100) / 100
    neutre = ask_float("  Neutre (%)", sc.get("neutre", 0.07) * 100) / 100
    opti = ask_float("  Optimiste (%)", sc.get("optimiste", 0.10) * 100) / 100
    seuil = ask_float("Seuil d'alerte concentration (%)", existant.get("seuil_concentration", 0.65) * 100) / 100
    return {"versement_mensuel": versement, "taux_sans_risque": taux_rf, "plafond_pea": plafond,
            "taux_scenarios": {"pessimiste": pess, "neutre": neutre, "optimiste": opti},
            "seuil_concentration": seuil}


def etape_poids_cibles(lignes: list, existants: dict) -> dict:
    titre("5 / 5 — Poids cibles (optionnel)")
    if not ask_bool("  Définir des poids cibles personnalisés ?", default=False):
        n = len(lignes)
        return {l["ticker"]: round(1 / n, 4) for l in lignes}

    poids = {}
    total = 0.0
    for l in lignes:
        defaut = existants.get(l["ticker"], round(1 / len(lignes), 4)) * 100
        p = ask_float(f"  Poids cible {l['nom'][:30]} (%)", defaut) / 100
        poids[l["ticker"]] = round(p, 4)
        total += p

    if abs(total - 1.0) > 0.01:
        avertissement(f"  Somme = {total*100:.1f}% ≠ 100% — normalisation automatique.")
        poids = {k: round(v / total, 4) for k, v in poids.items()}

    return poids


def afficher_resume(config: dict):
    titre("Résumé")
    u = config["utilisateur"]
    p = config["portefeuille"]
    param = config["parametres"]

    if RICH:
        console.print(f"  {u['nom'] or 'Anonyme'}, {u['age']} ans — retraite à {u['age_retraite']} ans "
                      f"(horizon : {u['age_retraite'] - u['age']} ans)")
        console.print(f"  Capital versé : [cyan]{p['capital_investi']:,.2f} €[/cyan]  |  {p['date_reference']}")
        table = Table(box=box.SIMPLE)
        table.add_column("Actif", style="bold")
        table.add_column("Ticker")
        table.add_column("Qté", justify="right")
        table.add_column("PRU", justify="right")
        table.add_column("Cours", justify="right")
        table.add_column("Valeur", justify="right")
        total_val = 0.0
        for l in p["lignes"]:
            total_val += l["valeur_actuelle"]
            table.add_row(l["nom"][:28], l["ticker"], str(l["quantite"]),
                          f"{l['pru']:.2f}", f"{l['cours_actuel']:.2f}", f"{l['valeur_actuelle']:,.2f}")
        console.print(table)
        pv = total_val - p["capital_investi"]
        console.print(f"  Valeur totale : [bold cyan]{total_val:,.2f} €[/bold cyan]  |  "
                      f"PV : [{'green' if pv >= 0 else 'red'}]{pv:+,.2f} € ({pv/p['capital_investi']*100:+.2f}%)[/]")
        console.print(f"  DCA : {param['versement_mensuel']} €/mois  |  "
                      f"Scénarios : {param['taux_scenarios']['pessimiste']*100:.0f}% / "
                      f"{param['taux_scenarios']['neutre']*100:.0f}% / {param['taux_scenarios']['optimiste']*100:.0f}%")
    else:
        print(f"\n  {u['nom'] or 'Anonyme'}, {u['age']} ans")
        for l in p["lignes"]:
            print(f"  {l['nom'][:30]:<32} {l['quantite']} × {l['pru']} PRU → {l['valeur_actuelle']:.2f} €")


def charger_existant() -> dict:
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            avertissement("portfolio.json corrompu — configuration vierge.")
    return {}


def main():
    if RICH:
        console.print(Panel(
            "[bold white]Assistant de configuration PEA[/bold white]\n"
            "[dim]Crée ou met à jour portfolio.json[/dim]",
            border_style="dark_blue", padding=(0, 4),
        ))
    else:
        print("\n=== Assistant de configuration PEA ===")

    if not YFINANCE:
        avertissement("yfinance non installé — cours non récupérés automatiquement.")

    existant = charger_existant()
    if existant and not ask_bool("Modifier la configuration existante ?", default=True):
        info("Aucune modification.")
        return

    utilisateur = etape_utilisateur(existant.get("utilisateur", {}))
    capital_info = etape_capital(existant.get("portefeuille", {}))
    lignes = etape_lignes(existant.get("portefeuille", {}).get("lignes", []))
    parametres = etape_parametres(existant.get("parametres", {}))
    poids_cibles = etape_poids_cibles(lignes, existant.get("poids_cibles", {}))

    config = {
        "utilisateur": utilisateur,
        "portefeuille": {**capital_info, "lignes": lignes},
        "parametres": parametres,
        "poids_cibles": poids_cibles,
    }

    afficher_resume(config)

    if ask_bool("\nSauvegarder ?", default=True):
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        succes(f"Sauvegardé → {CONFIG_PATH.resolve()}")
        if RICH:
            console.print("\n[bold]Lancez maintenant :[/bold]  [cyan]python dashboard.py[/cyan]")
        else:
            print("\nLancez : python dashboard.py")
    else:
        avertissement("Non sauvegardé.")


if __name__ == "__main__":
    main()
