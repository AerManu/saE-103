import os
import sys
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from chemins import DOSSIER_SRC, DOSSIER_A_TRAITER, coffre_ouvert
from journal import journaliser

PAGE_ENVOI = os.path.join(DOSSIER_SRC, "page_envoi.html")
# La page réduit déjà la photo (~1 Mo) ; 60 Mo = filet de sécurité pour un vieux navigateur
# qui enverrait la photo d'origine (un iPhone 48 Mpx peut dépasser 20 Mo)
TAILLE_MAX = 60 * 1024 * 1024
TAILLE_MORCEAU = 64 * 1024      # on lit et on écrit 64 Ko à la fois

# Port donné en argument (le service systemd lance "serveur.py 80"), 8000 par défaut pour les tests
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000


class ServeurTickets(BaseHTTPRequestHandler):

    def repondre(self, code, message=""):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(message.encode())

    def do_GET(self):
        """Le téléphone demande la page : on lui envoie page_envoi.html."""
        with open(PAGE_ENVOI, "rb") as f:
            contenu = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(contenu)

    def do_POST(self):
        """Le téléphone envoie une photo sur /envoi?nom=... : on l'enregistre dans a_traiter."""
        adresse = urlparse(self.path)
        if adresse.path != "/envoi":
            return self.repondre(404, "Adresse inconnue")

        # Coffre verrouillé : on refuse plutôt que d'écrire en clair sur le disque
        if not coffre_ouvert():
            return self.repondre(503, "Coffre verrouillé sur le poste")

        # Taille annoncée : absente ou énorme -> refus (évite qu'on remplisse la carte SD)
        try:
            taille = int(self.headers["Content-Length"])
        except (TypeError, ValueError):
            return self.repondre(411, "Taille manquante")
        if taille > TAILLE_MAX:
            return self.repondre(413, "Fichier trop gros")

        # Nom du fichier : basename empêche les noms piégés du genre ../../src/app.py
        nom = parse_qs(adresse.query).get("nom", ["photo.jpg"])[0]
        nom = os.path.basename(nom) or "photo.jpg"
        nom = time.strftime("%Y%m%d_%H%M%S") + "_" + nom

        # On écrit d'abord dans un fichier .part (ignoré par le surveillant),
        # puis on le renomme : le surveillant ne voit jamais une image à moitié écrite.
        destination = os.path.join(DOSSIER_A_TRAITER, nom)
        temporaire = destination + ".part"
        # Lecture par morceaux : même une grosse photo n'occupe que 64 Ko de mémoire à la fois
        reste = taille
        with open(temporaire, "wb") as f:
            while reste > 0:
                morceau = self.rfile.read(min(TAILLE_MORCEAU, reste))
                if not morceau:          # le téléphone a coupé la connexion en plein envoi
                    break
                f.write(morceau)
                reste -= len(morceau)
        if reste > 0:
            os.remove(temporaire)
            return self.repondre(400, "Envoi interrompu, réessaie")
        os.replace(temporaire, destination)

        journaliser("RECU", nom, f"{taille} octets")
        print("Ticket reçu :", nom)
        self.repondre(200, "OK")


if __name__ == "__main__":
    print(f"Serveur lancé sur le port {PORT}")
    HTTPServer(("0.0.0.0", PORT), ServeurTickets).serve_forever()
