import tkinter as tk
from tkinter import filedialog

from fenetre import analyser, ouvrir_fenetre


def scanner(racine):
    """Demande une image, l'analyse et ouvre la fenêtre de vérif. Attend qu'elle soit fermée."""
    chemin = filedialog.askopenfilename(
        parent=racine,
        title="Choisis un ticket",
        filetypes=[("Images", "*.jpg *.jpeg *.png")],
    )
    if chemin:  # "" si l'utilisateur a annulé
        infos = analyser(chemin)
        fen_verif = ouvrir_fenetre(racine, infos)
        racine.wait_window(fen_verif)  # bloque ici jusqu'à la fermeture de la fenêtre de vérif


if __name__ == "__main__":
    racine = tk.Tk()
    racine.withdraw()  # pas de fenêtre principale visible
    scanner(racine)
    racine.destroy()   # tout est fini : le programme se ferme
