"""Détection des doublons, à deux niveaux :

1. Même FICHIER envoyé deux fois -> on compare l'empreinte SHA-256 de l'image.
   Deux fichiers identiques octet par octet ont la même empreinte.
2. Même TICKET pris deux fois en photo (deux photos différentes, donc deux empreintes
   différentes) -> on regarde si une dépense avec la même date et le même montant
   est déjà dans le CSV.
"""
import os
import csv
import hashlib
from decimal import Decimal, InvalidOperation

from chemins import FICHIER_CSV, FICHIER_EMPREINTES


def empreinte(chemin):
    """Empreinte SHA-256 du fichier (64 caractères hexadécimaux)."""
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(65536), b""):   # lecture par morceaux de 64 Ko
            h.update(bloc)
    return h.hexdigest()


def image_deja_vue(emp):
    """True si une image avec cette empreinte a déjà été enregistrée."""
    if not os.path.exists(FICHIER_EMPREINTES):
        return False
    with open(FICHIER_EMPREINTES, encoding="utf-8") as f:
        return emp in f.read().split()


def memoriser(emp):
    """Retient l'empreinte d'une image dont le ticket vient d'être enregistré."""
    with open(FICHIER_EMPREINTES, "a", encoding="utf-8") as f:
        f.write(emp + "\n")


def ticket_deja_enregistre(date, ttc):
    """True si une dépense avec la même date et le même montant TTC existe déjà."""
    if not os.path.exists(FICHIER_CSV):
        return False
    with open(FICHIER_CSV, encoding="utf-8") as f:
        for ligne in csv.DictReader(f, delimiter=";"):
            try:
                if ligne["date"] == date and Decimal(ligne["ttc"]) == ttc:
                    return True
            except InvalidOperation:
                pass   # ligne abîmée dans le CSV : on l'ignore
    return False
