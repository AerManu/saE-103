import re
import sys
import csv
import os
import time
import subprocess
from decimal import Decimal
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from chemins import DOSSIER_EXPORTS, FICHIER_CSV, coffre_ouvert
from journal import journaliser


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


def filtrer_mois(depenses, mois):
    """Garde seulement les tickets du mois donné, au format "12/2026".

    L'OCR peut rendre "07/12/2026", "07.12.2026" ou "07/12/26" : on découpe
    la date et on compare le mois et l'année plutôt qu'un simple endswith.
    """
    mois_voulu, annee_voulue = mois.split("/")
    resultat = []
    for d in depenses:
        m = re.match(r"(\d{2})[/.-](\d{2})[/.-](\d{2,4})$", d["date"].strip())
        if not m:
            continue
        mois_ticket, annee_ticket = m.group(2), m.group(3)
        if len(annee_ticket) == 2:          # "26" -> "2026"
            annee_ticket = "20" + annee_ticket
        if mois_ticket == mois_voulu and annee_ticket == annee_voulue:
            resultat.append(d)
    return resultat


def recap_tva(depenses):
    """Regroupe par taux : {taux: [total_ht, total_tva]} en Decimal."""
    totaux = {}
    for d in depenses:
        taux = Decimal(d["taux"])          # Decimal pour que 5.5 < 10 < 20 au tri
        if taux not in totaux:
            totaux[taux] = [Decimal(0), Decimal(0)]
        totaux[taux][0] += Decimal(d["ht"])
        totaux[taux][1] += Decimal(d["tva"])
    return totaux


def generer_pdf(depenses, totaux, periode, nom_fichier="rapport.pdf"):
    """periode = ce qui s'affiche dans le titre ("12/2026", "11/2026 - restaurant"...)."""
    total_ttc, total_tva, total_ht = totaux
    chemin = os.path.join(DOSSIER_EXPORTS, nom_fichier)
    c = canvas.Canvas(chemin, pagesize=A4)

    # Titre
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 800, f"Rapport des dépenses - {periode}")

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

    # Récapitulatif TVA (TVA déductible par taux, pour la déclaration)
    recap = recap_tva(depenses)
    if y - 60 - 20 * (len(recap) + 1) < 50:   # pas la place pour tout le tableau : nouvelle page
        c.showPage()
        y = 830
    y -= 50
    c.setFont("Helvetica-Bold", 13)
    c.drawString(50, y, "Récapitulatif TVA")
    y -= 25
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, y, "Taux")
    c.drawString(150, y, "HT")
    c.drawString(250, y, "TVA")
    c.setFont("Helvetica", 10)
    for taux in sorted(recap, reverse=True):     # 20 %, 10 %, 5,5 %, 2,1 %
        ht, tva = recap[taux]
        y -= 20
        c.drawString(50, y, f"{taux} %")
        c.drawString(150, y, f"{ht} €")
        c.drawString(250, y, f"{tva} €")
    y -= 20
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, y, "Total")
    c.drawString(150, y, f"{total_ht} €")
    c.drawString(250, y, f"{total_tva} €")

    c.save()
    print("PDF créé :", chemin)
    return chemin

def prevenir(message):
    """Lancé depuis une icône, il n'y a pas de terminal : on prévient avec une petite fenêtre."""
    import tkinter as tk
    from tkinter import messagebox
    racine = tk.Tk()
    racine.withdraw()
    messagebox.showwarning("Rapport", message)
    racine.destroy()


if __name__ == "__main__":
    if not coffre_ouvert():
        prevenir("Le coffre est verrouillé : clique d'abord sur « Déverrouiller le coffre ».")
    elif not os.path.exists(FICHIER_CSV):
        prevenir("Aucune dépense enregistrée pour l'instant.")
    else:
        mois = time.strftime("%m/%Y")      # mois en cours, ex. "12/2026"
        depenses = filtrer_mois(lire_depenses(FICHIER_CSV), mois)
        totaux = calculer_totaux(depenses)
        chemin_pdf = generer_pdf(depenses, totaux, mois)
        journaliser("RAPPORT", f"rapport {mois}", f"{totaux[0]} € TTC")
        ouvrir_fichier(chemin_pdf)
