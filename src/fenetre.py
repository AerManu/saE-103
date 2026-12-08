import re
import sys
import csv
import os
import time
import tkinter as tk
from tkinter import messagebox
from decimal import Decimal, InvalidOperation

from extraction import lire_ticket, trouver_date, trouver_montant, trouver_fournisseur
from categorie import categoriser
from tva import calculer_ht, calculer_tva
from chemins import FICHIER_CSV
from doublons import empreinte, memoriser, ticket_deja_enregistre
from journal import journaliser

# Taux de TVA selon la catégorie (20 % par défaut)
TAUX_PAR_CATEGORIE = {
    "restaurant": Decimal("10"),
    "transport": Decimal("10"),
    "hebergement": Decimal("10"),
    "alimentation": Decimal("5.5"),
}


def normaliser_date(date):
    """Remet une date trouvée par l'OCR au format jj/mm/aaaa ("07.12.26" -> "07/12/2026").

    Si l'OCR n'a rien trouvé, on met la date du jour : le ticket est souvent scanné le jour même.
    """
    if not date:
        return time.strftime("%d/%m/%Y")
    jour, mois, annee = re.split(r"[/.-]", date)
    if len(annee) == 2:
        annee = "20" + annee
    return f"{jour}/{mois}/{annee}"


def analyser(chemin_image):
    """Lance toute la chaîne et renvoie un dictionnaire de résultats."""
    texte = lire_ticket(chemin_image)
    return {
        "date": normaliser_date(trouver_date(texte)),
        "fournisseur": trouver_fournisseur(texte) or "",
        "montant": str(trouver_montant(texte) or ""),
        "categorie": categoriser(texte),
        "fichier": os.path.basename(chemin_image),   # pour le journal
        "empreinte": empreinte(chemin_image),         # pour les doublons
    }


def enregistrer(ligne):
    """Ajoute une ligne à la fin du CSV (crée l'en-tête si le fichier est neuf)."""
    nouveau = not os.path.exists(FICHIER_CSV)
    with open(FICHIER_CSV, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        if nouveau:
            w.writerow(["date", "fournisseur", "categorie", "ttc", "taux", "ht", "tva"])
        w.writerow(ligne)


def ouvrir_fenetre(parent, infos):
    fen = tk.Toplevel(parent)
    fen.title("Vérification du ticket")

    champs = {}
    for i, cle in enumerate(["date", "fournisseur", "montant", "categorie"]):
        tk.Label(fen, text=cle.capitalize() + " :").grid(row=i, column=0, sticky="e", padx=5, pady=5)
        e = tk.Entry(fen, width=30)
        e.insert(0, infos[cle])
        e.grid(row=i, column=1, padx=5, pady=5)
        champs[cle] = e

    def valider():
        date = champs["date"].get().strip()
        if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", date):
            messagebox.showerror("Erreur", "La date doit être au format jj/mm/aaaa.", parent=fen)
            return
        try:
            ttc = Decimal(champs["montant"].get().replace(",", "."))
        except InvalidOperation:
            messagebox.showerror("Erreur", "Le montant n'est pas un nombre.", parent=fen)
            return
        if ticket_deja_enregistre(date, ttc):
            if not messagebox.askyesno(
                "Doublon ?",
                f"Une dépense du {date} de {ttc} € est déjà enregistrée.\n"
                "C'est peut-être le même ticket. L'enregistrer quand même ?",
                parent=fen,
            ):
                return
        cat = champs["categorie"].get().strip().lower()
        taux = TAUX_PAR_CATEGORIE.get(cat, Decimal("20"))
        ht = calculer_ht(ttc, taux)
        tva = calculer_tva(ttc, ht)
        enregistrer([date, champs["fournisseur"].get(), cat, ttc, taux, ht, tva])
        memoriser(infos["empreinte"])
        journaliser("ENREGISTRE", infos["fichier"], f"{ttc} €")
        messagebox.showinfo("OK", f"Enregistré : HT {ht} € / TVA {tva} €", parent=fen)
        fen.destroy()

    tk.Button(fen, text="Valider", command=valider).grid(row=4, column=0, columnspan=2, pady=10)
    return fen


if __name__ == "__main__":
    # Test seul : on crée une fenêtre principale juste pour accueillir la Toplevel
    racine = tk.Tk()
    ouvrir_fenetre(racine, analyser(sys.argv[1]))
    racine.mainloop()
