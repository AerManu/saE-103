import os
import re
import subprocess
import sys
import tempfile
from decimal import Decimal

from PIL import Image, ImageOps

COTE_MAX = 2500   # pixels : largement assez pour lire un ticket


def nettoyer_image(chemin_image):
    """Prépare la photo pour l'OCR et renvoie le chemin d'une copie nettoyée.

    - exif_transpose : remet droite une photo de téléphone prise en mode portrait
    - convert("L")   : passe en niveaux de gris (la couleur ne sert à rien pour lire)
    - autocontrast   : le plus sombre devient noir, le plus clair devient blanc

    Pas de seuil noir/blanc fixe : testé sur ticket1.png, il dégrade le résultat
    (128,00 lu "128,08"). Tesseract fait déjà sa propre binarisation, adaptée à l'image.
    """
    image = Image.open(chemin_image)
    image = ImageOps.exif_transpose(image)
    # Photo trop grande (ex. 48 Mpx) : on la réduit, sinon Tesseract est très lent sur le Pi
    image.thumbnail((COTE_MAX, COTE_MAX))
    image = image.convert("L")
    image = ImageOps.autocontrast(image)

    fd, chemin_propre = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    image.save(chemin_propre)
    return chemin_propre


def lire_ticket(chemin_image):
    chemin_propre = nettoyer_image(chemin_image)
    try:
        resultat = subprocess.run(
            ["tesseract", chemin_propre, "stdout", "-l", "fra"],
            capture_output=True, text=True
        )
    finally:
        os.remove(chemin_propre)   # on ne laisse pas traîner la copie temporaire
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