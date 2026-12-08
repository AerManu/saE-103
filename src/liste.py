"""Fenêtre « Mes tickets » : toutes les dépenses, avec tri, filtres et rapport PDF de la sélection.

- Filtres : par mois et par catégorie (listes déroulantes en haut)
- Tri : clic sur un titre de colonne (re-clic = ordre inverse)
- Bouton « Rapport PDF de la sélection » : fait le rapport des tickets affichés
  (ex. choisir 11/2026 -> rapport du mois dernier)
"""
import os
import re
import csv
import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal, InvalidOperation

from chemins import FICHIER_CSV, coffre_ouvert
from rapport import generer_pdf, ouvrir_fichier
from journal import journaliser

TOUS = "Tous"
COLONNES = [  # (clé dans le CSV, titre affiché, largeur, alignement)
    ("date", "Date", 90, "center"),
    ("fournisseur", "Fournisseur", 220, "w"),
    ("categorie", "Catégorie", 110, "w"),
    ("ht", "HT (€)", 80, "e"),
    ("tva", "TVA (€)", 80, "e"),
    ("ttc", "TTC (€)", 80, "e"),
]
COLONNES_MONTANT = ("ht", "tva", "ttc")


def lire_tickets():
    with open(FICHIER_CSV, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def decouper_date(ticket):
    """"07/12/2026" -> (2026, 12, 7). Date abîmée -> (0, 0, 0)."""
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", ticket.get("date", "").strip())
    if not m:
        return 0, 0, 0
    return int(m.group(3)), int(m.group(2)), int(m.group(1))


def mois_du_ticket(ticket):
    """"07/12/2026" -> "12/2026" (ou None si la date est abîmée)."""
    annee, mois, _ = decouper_date(ticket)
    return f"{mois:02d}/{annee}" if annee else None


def montant(ticket, cle):
    try:
        return Decimal(ticket[cle])
    except (InvalidOperation, TypeError, KeyError):
        return Decimal(0)


def cle_de_tri(colonne):
    """Fonction qui donne la valeur à comparer pour trier sur cette colonne."""
    if colonne == "date":
        return decouper_date                       # ordre chronologique, pas alphabétique
    if colonne in COLONNES_MONTANT:
        return lambda t: montant(t, colonne)       # 9 < 10 (en texte, "9" > "10" !)
    return lambda t: t.get(colonne, "").lower()


class FenetreTickets:

    def __init__(self, racine, tickets):
        self.racine = racine
        self.tickets = tickets
        self.selection = []
        self.tri_colonne = "date"
        self.tri_inverse = True        # plus récent en haut au départ

        racine.title("Mes tickets")
        racine.geometry("760x500")

        # --- Filtres ---
        filtres = tk.Frame(racine)
        filtres.pack(fill="x", padx=10, pady=(10, 0))

        mois = sorted({m for m in map(mois_du_ticket, tickets) if m},
                      key=lambda m: (m[3:], m[:2]), reverse=True)   # tri par année puis mois
        tk.Label(filtres, text="Mois :").pack(side="left")
        self.choix_mois = ttk.Combobox(filtres, values=[TOUS] + mois, state="readonly", width=10)
        self.choix_mois.set(TOUS)
        self.choix_mois.pack(side="left", padx=(5, 20))

        categories = sorted({t.get("categorie", "") for t in tickets if t.get("categorie")})
        tk.Label(filtres, text="Catégorie :").pack(side="left")
        self.choix_categorie = ttk.Combobox(filtres, values=[TOUS] + categories, state="readonly", width=14)
        self.choix_categorie.set(TOUS)
        self.choix_categorie.pack(side="left", padx=5)

        for liste in (self.choix_mois, self.choix_categorie):
            liste.bind("<<ComboboxSelected>>", lambda e: self.rafraichir())

        tk.Button(filtres, text="Rapport PDF de la sélection", command=self.faire_rapport).pack(side="right")

        # --- Tableau ---
        cadre = tk.Frame(racine)
        cadre.pack(fill="both", expand=True, padx=10, pady=10)
        self.tableau = ttk.Treeview(cadre, columns=[c[0] for c in COLONNES], show="headings")
        for cle, titre, largeur, align in COLONNES:
            # c=cle : on « fige » la valeur, sinon toutes les colonnes trieraient sur la dernière
            self.tableau.heading(cle, text=titre, command=lambda c=cle: self.trier(c))
            self.tableau.column(cle, width=largeur, anchor=align)
        defilement = ttk.Scrollbar(cadre, orient="vertical", command=self.tableau.yview)
        self.tableau.configure(yscrollcommand=defilement.set)
        self.tableau.pack(side="left", fill="both", expand=True)
        defilement.pack(side="right", fill="y")

        # --- Totaux ---
        self.totaux = tk.Label(racine, font=("Helvetica", 11, "bold"))
        self.totaux.pack(pady=(0, 10))

        self.rafraichir()

    def trier(self, colonne):
        if colonne == self.tri_colonne:
            self.tri_inverse = not self.tri_inverse     # re-clic : on inverse
        else:
            self.tri_colonne, self.tri_inverse = colonne, False
        self.rafraichir()

    def rafraichir(self):
        """Applique filtres + tri, puis remplit le tableau et les totaux."""
        mois = self.choix_mois.get()
        categorie = self.choix_categorie.get()
        self.selection = [
            t for t in self.tickets
            if (mois == TOUS or mois_du_ticket(t) == mois)
            and (categorie == TOUS or t.get("categorie") == categorie)
        ]
        self.selection.sort(key=cle_de_tri(self.tri_colonne), reverse=self.tri_inverse)

        # Petite flèche sur la colonne triée
        for cle, titre, _, _ in COLONNES:
            fleche = (" ▼" if self.tri_inverse else " ▲") if cle == self.tri_colonne else ""
            self.tableau.heading(cle, text=titre + fleche)

        self.tableau.delete(*self.tableau.get_children())
        for t in self.selection:
            self.tableau.insert("", "end", values=[t.get(c[0], "") for c in COLONNES])

        ttc, tva, ht = calculer_totaux_surs(self.selection)
        self.totaux.config(text=f"{len(self.selection)} ticket(s)    Total HT : {ht} €    "
                                f"TVA : {tva} €    TTC : {ttc} €")

    def faire_rapport(self):
        if not self.selection:
            messagebox.showinfo("Rapport", "Aucun ticket dans la sélection.", parent=self.racine)
            return
        mois, categorie = self.choix_mois.get(), self.choix_categorie.get()
        morceaux = [m for m in (mois, categorie) if m != TOUS]
        periode = " - ".join(morceaux) if morceaux else "tous les tickets"
        # Nom de fichier : rapport_11-2026_restaurant.pdf (pas de "/" dans un nom de fichier)
        nom = "rapport_" + ("_".join(morceaux).replace("/", "-") if morceaux else "complet") + ".pdf"

        # Le rapport suit l'ordre chronologique, quel que soit le tri affiché
        depenses = sorted(self.selection, key=decouper_date)
        totaux = calculer_totaux_surs(depenses)
        chemin = generer_pdf(depenses, totaux, periode, nom)
        journaliser("RAPPORT", nom, f"{totaux[0]} € TTC")
        ouvrir_fichier(chemin)


def calculer_totaux_surs(depenses):
    """Comme calculer_totaux de rapport.py (même ordre : ttc, tva, ht),
    mais une ligne abîmée du CSV compte pour 0 au lieu de tout faire planter."""
    return (sum((montant(t, "ttc") for t in depenses), Decimal(0)),
            sum((montant(t, "tva") for t in depenses), Decimal(0)),
            sum((montant(t, "ht") for t in depenses), Decimal(0)))


if __name__ == "__main__":
    racine = tk.Tk()
    if not coffre_ouvert():
        racine.withdraw()
        messagebox.showwarning("Mes tickets", "Le coffre est verrouillé : clique d'abord sur « Deverrouiller le coffre ».")
        racine.destroy()
    elif not os.path.exists(FICHIER_CSV):
        racine.withdraw()
        messagebox.showinfo("Mes tickets", "Aucun ticket enregistré pour l'instant.")
        racine.destroy()
    else:
        FenetreTickets(racine, lire_tickets())
        racine.mainloop()
