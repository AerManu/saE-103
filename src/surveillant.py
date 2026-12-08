import os
import sys
import shutil
import subprocess
import tkinter as tk

from fenetre import analyser, ouvrir_fenetre, DOSSIER_PROJET

DOSSIER_A_TRAITER = os.path.join(DOSSIER_PROJET, "tickets", "a_traiter")
DOSSIER_TRAITES = os.path.join(DOSSIER_PROJET, "tickets", "traites")
EXTENSIONS_IMAGES = (".jpg", ".jpeg", ".png")


def notifier(message):
    """Bulle de notification sur le Pi, simple print sous Windows."""
    if sys.platform == "win32":
        print("[Notification]", message)
    else:
        subprocess.run(["notify-send", "Poste comptable", message])


def traiter_fichier(chemin):
    """Analyse un ticket, ouvre la fenêtre de vérif, puis range l'image dans traites."""
    nom = os.path.basename(chemin)
    notifier(f"Nouveau ticket à vérifier : {nom}")
    infos = analyser(chemin)
    ouvrir_fenetre(fen, infos)

    destination = os.path.join(DOSSIER_TRAITES, nom)
    if os.path.exists(destination):  # même nom déjà traité : on ajoute un numéro
        base, ext = os.path.splitext(nom)
        n = 1
        while os.path.exists(destination):
            destination = os.path.join(DOSSIER_TRAITES, f"{base}_{n}{ext}")
            n += 1
    shutil.move(chemin, destination)


def surveiller():
    """Regarde dans a_traiter toutes les 5 s et traite les images trouvées."""
    # On se reprogramme en premier : même si un ticket plante, la surveillance continue
    fen.after(5000, surveiller)
    for nom in os.listdir(DOSSIER_A_TRAITER):
        if nom.lower().endswith(EXTENSIONS_IMAGES):
            traiter_fichier(os.path.join(DOSSIER_A_TRAITER, nom))


if __name__ == "__main__":
    os.makedirs(DOSSIER_A_TRAITER, exist_ok=True)
    os.makedirs(DOSSIER_TRAITES, exist_ok=True)

    fen = tk.Tk()
    fen.withdraw()  # fenêtre racine invisible : seules les fenêtres de vérif s'affichent

    surveiller()  # premier passage, ensuite elle se relance toute seule
    fen.mainloop()
