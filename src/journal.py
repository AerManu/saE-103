"""Journal des actions : une ligne par événement, pour pouvoir prouver ce qui a été fait."""
import time

from chemins import FICHIER_JOURNAL


def journaliser(action, fichier="", montant=""):
    """Ajoute une ligne au journal, ex. :
    08/12/2026 14:03:12 | ENREGISTRE | 20261208_140255_photo.jpg | 12.50 €
    On ouvre en mode "a" (ajout) : on n'efface jamais les anciennes lignes.
    """
    ligne = f"{time.strftime('%d/%m/%Y %H:%M:%S')} | {action:<10} | {fichier} | {montant}\n"
    try:
        with open(FICHIER_JOURNAL, "a", encoding="utf-8") as f:
            f.write(ligne)
    except OSError:
        pass   # coffre verrouillé : pas de journal (on n'écrit jamais en clair hors du coffre)
