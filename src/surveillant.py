import os
import sys
import queue
import shutil
import threading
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


def analyser_en_fond():
    """Tourne dans un fil (thread) à part : l'OCR est long sur le Pi, mais pendant ce temps
    les fenêtres de vérification restent utilisables.
    Prend les images dans a_analyser, met les résultats dans analyses.
    Tkinter n'est JAMAIS touché ici (Tk ne marche que dans le fil principal)."""
    while True:
        chemin = a_analyser.get()
        try:
            if image_deja_vue(empreinte(chemin)):
                analyses.put((chemin, "doublon"))
            else:
                analyses.put((chemin, analyser(chemin)))
        except Exception as erreur:   # image illisible, tesseract planté... la surveillance continue
            analyses.put((chemin, erreur))


def afficher_resultats():
    """Fil principal : pour chaque ticket analysé, ouvre tout de suite sa fenêtre de vérif."""
    while not analyses.empty():
        chemin, infos = analyses.get()
        nom = os.path.basename(chemin)
        if infos == "doublon":
            # Exactement la même image déjà enregistrée : on ne la repropose pas
            notifier(f"Doublon ignoré : {nom} a déjà été enregistré")
            journaliser("DOUBLON", nom)
            ranger(chemin, DOSSIER_DOUBLONS)
        elif isinstance(infos, Exception):
            notifier(f"Impossible de lire {nom} : rangé dans les photos, à saisir à la main")
            journaliser("ERREUR", nom, str(infos))
            ranger(chemin, DOSSIER_TRAITES)
        else:
            ouvrir_fenetre(fen, infos)
            ranger(chemin, DOSSIER_TRAITES)
        en_cours.discard(nom)


def surveiller():
    """Toutes les 2 s : envoie les nouvelles images à l'analyse et affiche celles qui sont prêtes."""
    # On se reprogramme en premier : même si un ticket plante, la surveillance continue
    fen.after(2000, surveiller)
    # Coffre verrouillé : on attend qu'il soit ouvert. Surtout ne PAS créer les dossiers
    # nous-mêmes, sinon on écrirait en clair là où le coffre doit se monter.
    if not coffre_ouvert():
        return
    afficher_resultats()
    for nom in sorted(os.listdir(DOSSIER_A_TRAITER)):
        if nom.lower().endswith(EXTENSIONS_IMAGES) and nom not in en_cours:
            en_cours.add(nom)   # pour ne pas l'envoyer deux fois à l'analyse
            notifier(f"Nouveau ticket : {nom} (lecture en cours...)")
            a_analyser.put(os.path.join(DOSSIER_A_TRAITER, nom))


if __name__ == "__main__":
    fen = tk.Tk()
    fen.withdraw()  # fenêtre racine invisible : seules les fenêtres de vérif s'affichent

    a_analyser = queue.Queue()   # images à lire (file d'attente : la 1re arrivée est la 1re lue)
    analyses = queue.Queue()     # résultats prêts à afficher
    en_cours = set()             # noms déjà envoyés à l'analyse
    threading.Thread(target=analyser_en_fond, daemon=True).start()

    surveiller()  # premier passage, ensuite elle se relance toute seule
    fen.mainloop()
