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

# Coffre : version CHIFFRÉE (sur le Pi ou sur une clé USB) et version DÉCHIFFRÉE (donnees/)
DOSSIER_DONNEES = os.path.join(DOSSIER_PROJET, "donnees")
COFFRE_PAR_DEFAUT = os.path.expanduser("~/.coffre_compta")
# Fichier qui retient où est le coffre (lu aussi par deverrouiller.sh et sauvegarde.sh)
FICHIER_EMPLACEMENT = os.path.expanduser("~/.config/poste-comptable/emplacement_coffre")

FICHIER_CSV = os.path.join(DOSSIER_EXPORTS, "depenses.csv")
FICHIER_JOURNAL = os.path.join(DOSSIER_EXPORTS, "journal.log")
FICHIER_EMPREINTES = os.path.join(DOSSIER_EXPORTS, "empreintes.txt")


def emplacement_coffre():
    """Dossier du coffre chiffré : celui choisi par le comptable, sinon ~/.coffre_compta."""
    try:
        with open(FICHIER_EMPLACEMENT, encoding="utf-8") as f:
            return f.read().strip() or COFFRE_PAR_DEFAUT
    except FileNotFoundError:
        return COFFRE_PAR_DEFAUT


def dossier_des_cles_usb():
    """Où apparaissent les clés USB sur le Pi : /media/<utilisateur>/<nom de la clé>."""
    import getpass
    dossier = os.path.join("/media", getpass.getuser())
    return dossier if os.path.isdir(dossier) else os.path.expanduser("~")


def coffre_ouvert():
    """True si les données sont accessibles (sur le Pi : coffre déverrouillé)."""
    return os.path.isdir(DOSSIER_EXPORTS) and os.path.isdir(DOSSIER_A_TRAITER)
