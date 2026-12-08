import sys
import csv
import os
import subprocess
from decimal import Decimal
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


DOSSIER_PROJET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHIER_CSV = os.path.join(DOSSIER_PROJET, "exports", "depenses.csv")

def ouvrir_fichier(chemin):
    """Ouvre un fichier avec le logiciel par défaut du système."""
    if sys.platform == "win32":
        os.startfile(chemin)
    else:
        subprocess.run(["xdg-open", chemin])

def lire_depenses(csv_file):
    depenses = []
    with open(csv_file, encoding="utf-8") as csvfile:
        for ligne in csv.DictReader(csvfile, delimiter=";"):
            depenses.append(ligne)
    return depenses

def calculer_totaux(depenses):
    total_ht = Decimal(0)
    total_ttc = Decimal(0)
    total_tva = Decimal(0)

    for d in depenses:
        total_ttc += Decimal(d["ttc"])
        total_tva += Decimal(d["tva"])
        total_ht += Decimal(d["ht"])
    return total_ttc, total_tva, total_ht


def generer_pdf(depenses, totaux):
    total_ttc, total_tva, total_ht = totaux
    chemin = os.path.join(DOSSIER_PROJET, "exports", "rapport.pdf")
    c = canvas.Canvas(chemin, pagesize=A4)

    # Titre
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 800, "Rapport des dépenses")

    # En-tête du tableau
    y = 760
    c.setFont("Helvetica-Bold", 10)
    for x, titre in [(50, "Date"), (130, "Fournisseur"), (300, "Catégorie"), (420, "HT"), (470, "TVA"), (520, "TTC")]:
        c.drawString(x, y, titre)

    # Une ligne par dépense
    c.setFont("Helvetica", 10)
    for d in depenses:
        y -= 20
        if y < 80:            # plus de place : nouvelle page
            c.showPage()
            c.setFont("Helvetica", 10)
            y = 800
        c.drawString(50, y, d["date"])
        c.drawString(130, y, d["fournisseur"][:25])
        c.drawString(300, y, d["categorie"])
        c.drawString(420, y, d["ht"])
        c.drawString(470, y, d["tva"])
        c.drawString(520, y, d["ttc"])

    # Totaux
    y -= 40
    c.setFont("Helvetica-Bold", 11)
    c.drawString(50, y, f"Total HT : {total_ht} €    Total TVA : {total_tva} €    Total TTC : {total_ttc} €")

    c.save()
    print("PDF créé :", chemin)
    return chemin

if __name__ == "__main__":
    if not os.path.exists(FICHIER_CSV):
        # Lancé depuis une icône, il n'y a pas de terminal : on prévient avec une petite fenêtre
        import tkinter as tk
        from tkinter import messagebox
        racine = tk.Tk()
        racine.withdraw()
        messagebox.showwarning("Rapport", "Aucune dépense enregistrée pour l'instant.")
        racine.destroy()
    else:
        depenses = lire_depenses(FICHIER_CSV)
        chemin_pdf = generer_pdf(depenses, calculer_totaux(depenses))
        ouvrir_fichier(chemin_pdf)
