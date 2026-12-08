"""Tous les chemins du projet au même endroit (avant, chaque fichier recalculait les siens)."""
import os

DOSSIER_SRC = os.path.dirname(os.path.abspath(__file__))
DOSSIER_PROJET = os.path.dirname(DOSSIER_SRC)

# Sur le Pi, tickets/ et exports/ sont des liens vers le coffre chiffré :
# ils n'existent vraiment que quand le coffre est déverrouillé.
DOSSIER_A_TRAITER = os.path.join(DOSSIER_PROJET, "tickets", "a_traiter")
DOSSIER_TRAITES = os.path.join(DOSSIER_PROJET, "tickets", "traites")
DOSSIER_DOUBLONS = os.path.join(DOSSIER_PROJET, "tickets", "doublons")
DOSSIER_EXPORTS = os.path.join(DOSSIER_PROJET, "exports")

FICHIER_CSV = os.path.join(DOSSIER_EXPORTS, "depenses.csv")
FICHIER_JOURNAL = os.path.join(DOSSIER_EXPORTS, "journal.log")
FICHIER_EMPREINTES = os.path.join(DOSSIER_EXPORTS, "empreintes.txt")


def coffre_ouvert():
    """True si les données sont accessibles (sur le Pi : coffre déverrouillé)."""
    return os.path.isdir(DOSSIER_EXPORTS) and os.path.isdir(DOSSIER_A_TRAITER)
