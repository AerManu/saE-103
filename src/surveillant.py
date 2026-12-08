import os
import sys
import shutil
import subprocess
import tkinter as tk

from fenetre import analyser, ouvrir_fenetre
from chemins import DOSSIER_A_TRAITER, DOSSIER_TRAITES, DOSSIER_DOUBLONS, coffre_ouvert
from doublons import empreinte, image_deja_vue
from journal import journaliser

EXTENSIONS_IMAGES = (".jpg", ".jpeg", ".png")


def notifier(message):
    """Bulle de notification sur le Pi, simple print sous Windows."""
    if sys.platform == "win32":
        print("[Notification]", message)
    else:
        subprocess.run(["notify-send", "Poste comptable", message])


def ranger(chemin, dossier):
    """Déplace le fichier dans dossier (ajoute _1, _2... si le nom est déjà pris)."""
    os.makedirs(dossier, exist_ok=True)
    nom = os.path.basename(chemin)
    destination = os.path.join(dossier, nom)
    base, ext = os.path.splitext(nom)
    n = 1
    while os.path.exists(destination):
        destination = os.path.join(dossier, f"{base}_{n}{ext}")
        n += 1
    shutil.move(chemin, destination)


def traiter_fichier(chemin):
    """Analyse un ticket, ouvre la fenêtre de vérif, puis range l'image dans traites."""
    nom = os.path.basename(chemin)

    # Exactement la même image déjà enregistrée : on ne la repropose pas
    if image_deja_vue(empreinte(chemin)):
        notifier(f"Doublon ignoré : {nom} a déjà été enregistré")
        journaliser("DOUBLON", nom)
        ranger(chemin, DOSSIER_DOUBLONS)
        return

    notifier(f"Nouveau ticket à vérifier : {nom}")
    infos = analyser(chemin)
    ouvrir_fenetre(fen, infos)
    ranger(chemin, DOSSIER_TRAITES)


def surveiller():
    """Regarde dans a_traiter toutes les 5 s et traite les images trouvées."""
    # On se reprogramme en premier : même si un ticket plante, la surveillance continue
    fen.after(5000, surveiller)
    # Coffre verrouillé : on attend qu'il soit ouvert. Surtout ne PAS créer les dossiers
    # nous-mêmes, sinon on écrirait en clair là où le coffre doit se monter.
    if not coffre_ouvert():
        return
    for nom in os.listdir(DOSSIER_A_TRAITER):
        if nom.lower().endswith(EXTENSIONS_IMAGES):
            traiter_fichier(os.path.join(DOSSIER_A_TRAITER, nom))


if __name__ == "__main__":
    fen = tk.Tk()
    fen.withdraw()  # fenêtre racine invisible : seules les fenêtres de vérif s'affichent

    surveiller()  # premier passage, ensuite elle se relance toute seule
    fen.mainloop()
