import re
import subprocess
import sys
from decimal import Decimal

def lire_ticket(chemin_image):
    resultat = subprocess.run(
        ["tesseract", chemin_image, "stdout", "-l", "fra"],
        capture_output=True, text=True
    )
    return resultat.stdout

def trouver_date(texte):
    m = re.search(r"\b(\d{2})[/.-](\d{2})[/.-](\d{2,4})\b", texte)
    return m.group(0) if m else None

def trouver_montant(texte):
    for ligne in texte.splitlines():
        if re.search(r"total|ttc|a payer|à payer", ligne, re.IGNORECASE):
            m = re.search(r"(\d+[.,]\d{2})", ligne)
            if m:
                return Decimal(m.group(1).replace(",", "."))
    return None

def trouver_fournisseur(texte):
    for ligne in texte.splitlines():
        if ligne.strip():
            return ligne.strip()
    return None

if __name__ == "__main__":
    texte = lire_ticket(sys.argv[1])
    print("--- Texte brut ---")
    print(texte)
    print("--- Extraction ---")
    print("Fournisseur :", trouver_fournisseur(texte))
    print("Date        :", trouver_date(texte))
    print("Montant TTC :", trouver_montant(texte))