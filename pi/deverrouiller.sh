#!/bin/bash
# Déverrouille le coffre. Lancé par l'icône du bureau, SANS terminal :
# le mot de passe est demandé dans une petite fenêtre (zenity).
PROJET="$(cd "$(dirname "$0")/.." && pwd)"
DONNEES="$PROJET/donnees"
# Où est le coffre chiffré ? (choisi avec « Emplacement du coffre », sinon sur le Pi)
COFFRE="$(cat "$HOME/.config/poste-comptable/emplacement_coffre" 2> /dev/null)"
COFFRE="${COFFRE:-$HOME/.coffre_compta}"

if mountpoint -q "$DONNEES"; then
    notify-send "Poste comptable" "Le coffre est déjà déverrouillé."
    exit 0
fi

if [ ! -f "$COFFRE/gocryptfs.conf" ]; then
    zenity --error --title="Coffre" --text="Coffre introuvable :\n$COFFRE\n\nS'il est sur une clé USB, branche-la puis réessaie."
    exit 1
fi

# -extpass : gocryptfs lance ce programme pour obtenir le mot de passe
# (un -extpass par argument, car le titre contient des espaces)
if gocryptfs -extpass zenity -extpass --password -extpass "--title=Coffre du poste comptable" \
             "$COFFRE" "$DONNEES"; then
    notify-send "Poste comptable" "Coffre déverrouillé"
    # Relance le surveillant s'il a été arrêté par « Verrouiller le coffre »
    if ! pgrep -u "$(id -u)" -f surveillant.py > /dev/null; then
        ( cd "$PROJET/src" && setsid python3 surveillant.py > /dev/null 2>&1 & )
    fi
else
    zenity --error --title="Coffre" --text="Mot de passe incorrect (ou annulé).\nClique à nouveau sur l'icône pour réessayer."
fi
