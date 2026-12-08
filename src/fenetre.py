import sys
import csv
import os
import tkinter as tk
from tkinter import messagebox
from decimal import Decimal, InvalidOperation

from extraction import lire_ticket, trouver_date, trouver_montant, trouver_fournisseur
from categorie import categoriser
from tva import calculer_ht, calculer_tva

# Taux de TVA selon la catégorie (20 % par défaut)
TAUX_PAR_CATEGORIE = {
    "restaurant": Decimal("10"),
    "transport": Decimal("10"),
    "hebergement": Decimal("10"),
    "alimentation": Decimal("5.5"),
}

DOSSIER_PROJET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHIER_CSV = os.path.join(DOSSIER_PROJET, "exports", "depenses.csv")


def analyser(chemin_image):
    """Lance toute la chaîne et renvoie un dictionnaire de résultats."""
    texte = lire_ticket(chemin_image)
    return {
        "date": trouver_date(texte) or "",
        "fournisseur": trouver_fournisseur(texte) or "",
        "montant": str(trouver_montant(texte) or ""),
        "categorie": categoriser(texte),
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
        try:
            ttc = Decimal(champs["montant"].get().replace(",", "."))
        except InvalidOperation:
            messagebox.showerror("Erreur", "Le montant n'est pas un nombre.")
            return
        cat = champs["categorie"].get().strip().lower()
        taux = TAUX_PAR_CATEGORIE.get(cat, Decimal("20"))
        ht = calculer_ht(ttc, taux)
        tva = calculer_tva(ttc, ht)
        enregistrer([champs["date"].get(), champs["fournisseur"].get(), cat, ttc, taux, ht, tva])
        messagebox.showinfo("OK", f"Enregistré : HT {ht} € / TVA {tva} €")
        fen.destroy()

    tk.Button(fen, text="Valider", command=valider).grid(row=4, column=0, columnspan=2, pady=10)
    return fen


if __name__ == "__main__":
    # Test seul : on crée une fenêtre principale juste pour accueillir la Toplevel
    racine = tk.Tk()
    ouvrir_fenetre(racine, analyser(sys.argv[1]))
    racine.mainloop()
