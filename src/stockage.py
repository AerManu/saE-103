"""Fenêtre « Emplacement du coffre » : garder le coffre chiffré sur le Pi, ou le mettre sur une clé USB.

Le coffre reste CHIFFRÉ où qu'il soit : sur la clé, ce sont des fichiers illisibles.
Pour lire les tickets, on branche la clé sur le Pi et on clique sur « Deverrouiller le coffre ».
"""
import os
import sys
import shutil
import signal
import time
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox

from chemins import (DOSSIER_DONNEES, COFFRE_PAR_DEFAUT, FICHIER_EMPLACEMENT,
                     emplacement_coffre, dossier_des_cles_usb)
from journal import journaliser

NOM_SUR_LA_CLE = "coffre_compta"


def est_un_coffre(dossier):
    return os.path.isfile(os.path.join(dossier, "gocryptfs.conf"))


def demonter():
    """Essaie de démonter le coffre (fusermount3, sinon fusermount). True si c'est bon."""
    for commande in (["fusermount3", "-u", DOSSIER_DONNEES], ["fusermount", "-u", DOSSIER_DONNEES]):
        try:
            if subprocess.run(commande, stderr=subprocess.DEVNULL).returncode == 0:
                return True
        except FileNotFoundError:
            pass
    return False


def processus_qui_bloquent():
    """{pid: commande} des programmes qui utilisent encore le coffre.
    On regarde dans /proc : le dossier courant (cwd), les fichiers ouverts (fd)
    et les fichiers chargés en mémoire (maps) de chaque programme."""
    def dans_le_coffre(chemin):
        return chemin == DOSSIER_DONNEES or chemin.startswith(DOSSIER_DONNEES + os.sep)

    resultat = {}
    for pid in os.listdir("/proc"):
        if not pid.isdigit() or int(pid) == os.getpid():
            continue
        base = os.path.join("/proc", pid)
        chemins = []
        try:
            chemins.append(os.readlink(base + "/cwd"))
        except OSError:
            pass
        try:
            for fd in os.listdir(base + "/fd"):
                try:
                    chemins.append(os.readlink(f"{base}/fd/{fd}"))
                except OSError:
                    pass
        except OSError:
            pass
        try:
            with open(base + "/maps", encoding="utf-8", errors="replace") as f:
                chemins += [ligne.split(maxsplit=5)[-1].strip() for ligne in f if "/" in ligne]
        except OSError:
            pass
        if any(dans_le_coffre(c) for c in chemins):
            try:
                with open(base + "/cmdline", "rb") as f:
                    commande = f.read().replace(b"\0", b" ").decode(errors="replace").strip()
            except OSError:
                commande = "?"
            resultat[int(pid)] = commande or "?"
    return resultat


def fermer_coffre(fenetre=None):
    """Verrouille le coffre s'il est ouvert. Renvoie True si c'est bon.

    1. on essaie directement ;
    2. sinon on arrête le surveillant (programme invisible lancé à l'ouverture de session),
       il sera relancé par « Deverrouiller le coffre » ;
    3. sinon on montre quels programmes bloquent et on propose de les fermer.
    """
    if sys.platform == "win32" or not os.path.ismount(DOSSIER_DONNEES):
        return True
    if demonter():
        return True

    subprocess.run(["pkill", "-u", str(os.getuid()), "-f", "surveillant.py"])
    time.sleep(1)
    if demonter():
        return True

    bloqueurs = processus_qui_bloquent()
    if bloqueurs and fenetre is not None:
        liste = "\n".join(f"- {commande[:70]}" for commande in bloqueurs.values())
        if messagebox.askyesno("Coffre", "Ces programmes utilisent encore le coffre :\n\n"
                               f"{liste}\n\nLes fermer pour verrouiller ?", parent=fenetre):
            for pid in bloqueurs:
                try:
                    os.kill(pid, signal.SIGTERM)
                except OSError:
                    pass
            time.sleep(1)
            return demonter()
    return False


def verrouiller_depuis_icone():
    """Icône « Verrouiller le coffre » (appelée par pi/verrouiller.sh)."""
    racine = tk.Tk()
    racine.withdraw()
    if not os.path.ismount(DOSSIER_DONNEES):
        subprocess.run(["notify-send", "Poste comptable", "Le coffre est déjà verrouillé."])
    elif fermer_coffre(racine):
        os.sync()   # tout est bien écrit (utile si le coffre est sur une clé USB)
        subprocess.run(["notify-send", "Poste comptable", "Coffre verrouillé. Tu peux débrancher la clé USB."])
    else:
        messagebox.showerror("Coffre", "Impossible de verrouiller le coffre : un programme l'utilise encore.\n"
                             "Ferme les fenêtres (rapport PDF, dossier de photos...) puis réessaie.",
                             parent=racine)
    racine.destroy()


def retenir_emplacement(dossier):
    os.makedirs(os.path.dirname(FICHIER_EMPLACEMENT), exist_ok=True)
    with open(FICHIER_EMPLACEMENT, "w", encoding="utf-8") as f:
        f.write(dossier + "\n")


def contenu(dossier):
    """{chemin relatif: taille} de tous les fichiers : pour vérifier qu'une copie est complète."""
    resultat = {}
    for racine, _, fichiers in os.walk(dossier):
        for nom in fichiers:
            chemin = os.path.join(racine, nom)
            resultat[os.path.relpath(chemin, dossier)] = os.path.getsize(chemin)
    return resultat


def deplacer_coffre(fenetre, destination):
    """Déplace le coffre chiffré vers destination (copie, vérification, puis suppression de l'ancien)."""
    actuel = emplacement_coffre()
    if os.path.abspath(destination) == os.path.abspath(actuel):
        messagebox.showinfo("Coffre", "Le coffre est déjà à cet endroit.", parent=fenetre)
        return

    # La clé contient déjà un coffre (ex. on la rebranche) : on l'utilise tel quel
    if est_un_coffre(destination):
        if messagebox.askyesno("Coffre trouvé",
                               f"Il y a déjà un coffre ici :\n{destination}\n\nUtiliser ce coffre ?\n"
                               "(le coffre actuel n'est ni modifié ni supprimé)", parent=fenetre):
            if not fermer_coffre(fenetre):
                messagebox.showerror("Coffre", "Impossible de verrouiller le coffre : ferme les fenêtres "
                                     "qui utilisent des tickets, puis réessaie.", parent=fenetre)
                return
            retenir_emplacement(destination)
            journaliser("COFFRE", f"utilise {destination}")
            messagebox.showinfo("Coffre", "C'est fait. Clique sur « Deverrouiller le coffre » pour l'ouvrir.",
                                parent=fenetre)
        return

    if not est_un_coffre(actuel):
        messagebox.showerror("Coffre", f"Coffre actuel introuvable :\n{actuel}\n\n"
                             "S'il est sur une clé USB, branche-la puis réessaie.", parent=fenetre)
        return
    if os.path.exists(destination) and os.listdir(destination):
        messagebox.showerror("Coffre", f"Le dossier {destination} existe déjà et n'est pas vide.", parent=fenetre)
        return
    if not messagebox.askyesno("Déplacer le coffre",
                               f"Déplacer le coffre\n  de : {actuel}\n  vers : {destination} ?\n\n"
                               "Le coffre va être verrouillé pendant le déplacement.", parent=fenetre):
        return
    if not fermer_coffre(fenetre):
        messagebox.showerror("Coffre", "Impossible de verrouiller le coffre : ferme les fenêtres "
                             "qui utilisent des tickets, puis réessaie.", parent=fenetre)
        return

    # 1. Copie (copyfile : contenu seulement, car une clé USB en FAT/exFAT ne gère pas les droits Linux)
    try:
        shutil.copytree(actuel, destination, copy_function=shutil.copyfile, dirs_exist_ok=True)
    except OSError as e:
        messagebox.showerror("Coffre", f"La copie a échoué (clé pleine ou retirée ?) :\n{e}\n\n"
                             "Rien n'a été changé : le coffre est toujours à l'ancien endroit.", parent=fenetre)
        return
    # 2. Vérification : mêmes fichiers, mêmes tailles. Sinon on garde l'ancien.
    if contenu(actuel) != contenu(destination):
        messagebox.showerror("Coffre", "La copie est incomplète. Rien n'a été changé : "
                             "le coffre est toujours à l'ancien endroit.", parent=fenetre)
        return
    # 3. On bascule, puis on supprime l'ancien (la copie est vérifiée)
    retenir_emplacement(destination)
    shutil.rmtree(actuel)
    if sys.platform != "win32":
        os.sync()   # écrit vraiment tout sur la clé avant qu'on la débranche
    journaliser("COFFRE", f"déplacé vers {destination}")
    messagebox.showinfo("Coffre", f"Coffre déplacé vers :\n{destination}\n\n"
                        "Clique sur « Deverrouiller le coffre » pour l'ouvrir.\n"
                        "Avant de débrancher la clé : « Verrouiller le coffre ».", parent=fenetre)


def fenetre_stockage():
    fen = tk.Tk()
    fen.title("Emplacement du coffre")
    fen.geometry("480x260")

    etat = tk.Label(fen, justify="left", wraplength=450)
    etat.pack(padx=15, pady=15, anchor="w")

    def mettre_a_jour():
        actuel = emplacement_coffre()
        ou = "sur le Pi" if os.path.abspath(actuel) == os.path.abspath(COFFRE_PAR_DEFAUT) else "sur une clé USB"
        present = "" if est_un_coffre(actuel) else "\n⚠ Introuvable en ce moment : branche la clé USB."
        etat.config(text=f"Le coffre (chiffré) est actuellement {ou} :\n{actuel}{present}")

    def vers_le_pi():
        deplacer_coffre(fen, COFFRE_PAR_DEFAUT)
        mettre_a_jour()

    def vers_une_cle():
        cle = filedialog.askdirectory(parent=fen, title="Choisis la clé USB",
                                      initialdir=dossier_des_cles_usb())
        if cle:
            deplacer_coffre(fen, os.path.join(cle, NOM_SUR_LA_CLE))
            mettre_a_jour()

    tk.Button(fen, text="Mettre le coffre sur une clé USB…", width=32, height=2,
              command=vers_une_cle).pack(pady=4)
    tk.Button(fen, text="Remettre le coffre sur le Pi", width=32, height=2,
              command=vers_le_pi).pack(pady=4)
    tk.Label(fen, text="Clé USB : toujours « Verrouiller le coffre » avant de la débrancher.",
             fg="gray30").pack(pady=(10, 0))

    mettre_a_jour()
    fen.mainloop()


if __name__ == "__main__":
    if "--verrouiller" in sys.argv:
        verrouiller_depuis_icone()
    else:
        fenetre_stockage()
