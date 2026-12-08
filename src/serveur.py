import os
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from fenetre import DOSSIER_PROJET

DOSSIER_SRC = os.path.dirname(os.path.abspath(__file__))
PAGE_ENVOI = os.path.join(DOSSIER_SRC, "page_envoi.html")
DOSSIER_A_TRAITER = os.path.join(DOSSIER_PROJET, "tickets", "a_traiter")
PORT = 8000


class ServeurTickets(BaseHTTPRequestHandler):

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
            self.send_response(404)
            self.end_headers()
            return

        # Nom du fichier : basename empêche les noms piégés du genre ../../src/app.py
        nom = parse_qs(adresse.query).get("nom", ["photo.jpg"])[0]
        nom = os.path.basename(nom) or "photo.jpg"
        nom = time.strftime("%Y%m%d_%H%M%S") + "_" + nom

        taille = int(self.headers["Content-Length"])
        donnees = self.rfile.read(taille)

        # On écrit d'abord dans un fichier .part (ignoré par le surveillant),
        # puis on le renomme : le surveillant ne voit jamais une image à moitié écrite.
        destination = os.path.join(DOSSIER_A_TRAITER, nom)
        temporaire = destination + ".part"
        with open(temporaire, "wb") as f:
            f.write(donnees)
        os.replace(temporaire, destination)

        print("Ticket reçu :", nom)
        self.send_response(200)
        self.end_headers()


if __name__ == "__main__":
    os.makedirs(DOSSIER_A_TRAITER, exist_ok=True)
    print(f"Serveur lancé sur le port {PORT}")
    HTTPServer(("0.0.0.0", PORT), ServeurTickets).serve_forever()
