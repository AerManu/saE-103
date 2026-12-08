"""« Exporter vers une clé USB » : copie EN CLAIR des tickets pour les lire sur n'importe quel ordinateur.

Copie dans <clé>/Export_compta_2026-12-08_1530/ :
  depenses.csv, journal.log, les rapports PDF, et les photos dans photos/
Attention : cette copie n'est PAS chiffrée (c'est le but : l'ouvrir ailleurs).
"""
import os
import sys
import time
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox

from chemins import DOSSIER_EXPORTS, DOSSIER_TRAITES, coffre_ouvert, dossier_des_cles_usb
from journal import journaliser


def exporter(destination):
    """Copie les fichiers utiles vers destination. Renvoie le nombre de fichiers copiés."""
    os.makedirs(os.path.join(destination, "photos"), exist_ok=True)
    n = 0
    for nom in sorted(os.listdir(DOSSIER_EXPORTS)):
        if nom.endswith((".csv", ".pdf", ".log")):          # pas empreintes.txt (usage interne)
            shutil.copyfile(os.path.join(DOSSIER_EXPORTS, nom), os.path.join(destination, nom))
            n += 1
    if os.path.isdir(DOSSIER_TRAITES):
        for nom in sorted(os.listdir(DOSSIER_TRAITES)):
            shutil.copyfile(os.path.join(DOSSIER_TRAITES, nom), os.path.join(destination, "photos", nom))
            n += 1
    if sys.platform != "win32":
        os.sync()   # tout est vraiment écrit sur la clé
    return n


if __name__ == "__main__":
    racine = tk.Tk()
    racine.withdraw()
    if not coffre_ouvert():
        messagebox.showwarning("Export", "Le coffre est verrouillé : clique d'abord sur « Deverrouiller le coffre ».")
    else:
        cle = filedialog.askdirectory(title="Choisis la clé USB", initialdir=dossier_des_cles_usb())
        if cle and messagebox.askyesno(
                "Export en clair",
                f"Copier les tickets, le CSV et les rapports sur :\n{cle}\n\n"
                "⚠ Cette copie ne sera PAS protégée par mot de passe.\nContinuer ?"):
            destination = os.path.join(cle, time.strftime("Export_compta_%Y-%m-%d_%H%M"))
            try:
                n = exporter(destination)
            except OSError as e:
                messagebox.showerror("Export", f"L'export a échoué (clé pleine ou retirée ?) :\n{e}")
            else:
                journaliser("EXPORT", destination, f"{n} fichiers")
                messagebox.showinfo("Export", f"{n} fichiers copiés dans :\n{destination}\n\n"
                                    "Tu peux éjecter la clé.")
    racine.destroy()
