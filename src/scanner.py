import tkinter as tk
from tkinter import filedialog, messagebox

from fenetre import analyser, ouvrir_fenetre
from chemins import coffre_ouvert
from doublons import empreinte, image_deja_vue


def scanner(racine):
    """Demande une image, l'analyse et ouvre la fenêtre de vérif. Attend qu'elle soit fermée."""
    if not coffre_ouvert():
        messagebox.showerror("Coffre verrouillé",
                             "Clique d'abord sur « Déverrouiller le coffre ».", parent=racine)
        return
    chemin = filedialog.askopenfilename(
        parent=racine,
        title="Choisis un ticket",
        filetypes=[("Images", "*.jpg *.jpeg *.png")],
    )
    if not chemin:  # "" si l'utilisateur a annulé
        return
    if image_deja_vue(empreinte(chemin)):
        if not messagebox.askyesno("Doublon",
                                   "Cette image a déjà été enregistrée.\nLa traiter quand même ?",
                                   parent=racine):
            return
    infos = analyser(chemin)
    fen_verif = ouvrir_fenetre(racine, infos)
    racine.wait_window(fen_verif)  # bloque ici jusqu'à la fermeture de la fenêtre de vérif


if __name__ == "__main__":
    racine = tk.Tk()
    racine.withdraw()  # pas de fenêtre principale visible
    scanner(racine)
    racine.destroy()   # tout est fini : le programme se ferme
