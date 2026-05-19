import sys
import os
import importlib
import matplotlib.pyplot as plt
import matplotlib.backends.backend_pdf as pdf_backend

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.prompt import Prompt, Confirm
    from rich import box
    RICH = True
except ImportError:
    RICH = False

from data_pea import VALEUR_ACTUELLE_TOTALE, CAPITAL_INVESTI, DATE_REFERENCE, NOM_UTILISATEUR

console = Console() if RICH else None

MODULES = {
    "1": ("Performance & rendement",        "performance"),
    "2": ("Métriques de risque",             "risk_metrics"),
    "3": ("Corrélation entre actifs",        "correlation"),
    "4": ("Allocation & exposition",         "allocation"),
    "5": ("Simulation DCA",                  "simulation_dca"),
    "6": ("Monte Carlo",                     "monte_carlo"),
    "7": ("Calculateur d'objectifs",         "objectifs"),
    "T": ("Tout afficher",                   "__all__"),
    "P": ("Exporter PDF",                    "__pdf__"),
    "Q": ("Quitter",                         "__quit__"),
}


def banniere():
    if not RICH:
        print("\n=== DASHBOARD PEA ===")
        return
    pv = VALEUR_ACTUELLE_TOTALE - CAPITAL_INVESTI
    pct = (pv / CAPITAL_INVESTI) * 100
    nom_str = f"[bold]{NOM_UTILISATEUR}[/bold] — " if NOM_UTILISATEUR else ""
    console.print(Panel(
        f"{nom_str}[bold white]DASHBOARD PEA[/bold white]\n"
        f"Valeur : [bold cyan]{VALEUR_ACTUELLE_TOTALE:,.2f} €[/bold cyan]  "
        f"│  Capital : {CAPITAL_INVESTI:,.0f} €  "
        f"│  PV : [{'green' if pv >= 0 else 'red'}]{pv:+,.2f} € ({pct:+.2f}%)[/]  "
        f"│  {DATE_REFERENCE}",
        border_style="dark_blue", padding=(0, 2),
    ))


def menu():
    if not RICH:
        print("\nModules disponibles :")
        for key, (label, _) in MODULES.items():
            print(f"  [{key}] {label}")
        return input("\nChoix : ").strip().upper()

    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column("Touche", style="bold cyan", justify="center", width=6)
    table.add_column("Module")
    for key, (label, _) in MODULES.items():
        style = "bold green" if key in ("T", "P") else ("bold red" if key == "Q" else "")
        table.add_row(f"[{key}]", f"[{style}]{label}[/{style}]" if style else label)
    console.print(table)
    return Prompt.ask("\n[bold]Votre choix[/bold]").strip().upper()


def lancer_module(nom_module: str, show: bool = True) -> list:
    try:
        mod = importlib.import_module(nom_module)
        importlib.reload(mod)
    except ModuleNotFoundError as e:
        msg = f"Module '{nom_module}' introuvable : {e}"
        console.print(f"[red]{msg}[/red]") if RICH else print(msg)
        return []
    if not hasattr(mod, "run"):
        return []
    try:
        return mod.run(show=show) or []
    except Exception as e:
        msg = f"Erreur dans {nom_module}.run() : {e}"
        console.print(f"[red]{msg}[/red]") if RICH else print(msg)
        import traceback
        traceback.print_exc()
        return []


def tout_afficher():
    all_figs = []
    modules_exec = [v[1] for k, v in MODULES.items() if v[1] not in ("__all__", "__pdf__", "__quit__")]
    for nom in modules_exec:
        console.rule(f"[bold]{nom}[/bold]") if RICH else print(f"\n{'='*40}\n{nom}")
        all_figs.extend(lancer_module(nom, show=False))
    plt.show()
    return all_figs


def exporter_pdf(figs: list, chemin: str = "rapport_pea.pdf"):
    if not figs:
        console.print("[yellow]Aucun graphique à exporter.[/yellow]") if RICH else print("Aucun graphique.")
        return
    with pdf_backend.PdfPages(chemin) as pdf_file:
        for fig in figs:
            pdf_file.savefig(fig, bbox_inches="tight", facecolor="white")
    msg = f"PDF exporté : {os.path.abspath(chemin)}"
    console.print(f"[green bold]{msg}[/green bold]") if RICH else print(msg)


def boucle_principale():
    while True:
        banniere()
        choix = menu()

        if choix == "Q":
            console.print("[bold]Au revoir ![/bold]") if RICH else print("Au revoir !")
            break
        elif choix == "T":
            tout_afficher()
        elif choix == "P":
            figs = tout_afficher()
            chemin = Prompt.ask("Nom du fichier PDF", default="rapport_pea.pdf") if RICH else "rapport_pea.pdf"
            exporter_pdf(figs, chemin)
        elif choix in MODULES:
            console.rule(f"[bold]{MODULES[choix][0]}[/bold]") if RICH else None
            lancer_module(MODULES[choix][1], show=True)
        else:
            console.print(f"[yellow]Choix '{choix}' invalide.[/yellow]") if RICH else print(f"Choix invalide : {choix}")

        if RICH:
            Confirm.ask("\n[dim]Appuyez sur Entrée pour continuer[/dim]", default=True)
        else:
            input("\nEntrée pour continuer...")


def main():
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        modules_valides = {v[1]: v[1] for v in MODULES.values() if v[1] not in ("__all__", "__pdf__", "__quit__")}
        if arg in modules_valides:
            lancer_module(arg, show=True)
        elif arg in ("all", "tout"):
            tout_afficher()
        elif arg == "pdf":
            exporter_pdf(tout_afficher(), sys.argv[2] if len(sys.argv) > 2 else "rapport_pea.pdf")
        else:
            print(f"Module inconnu : {arg}")
            print("Disponibles :", ", ".join(modules_valides))
    else:
        boucle_principale()


if __name__ == "__main__":
    main()
