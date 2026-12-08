#!/bin/bash
# Déverrouille le coffre. Lancé par l'icône du bureau, SANS terminal :
# le mot de passe est demandé dans une petite fenêtre (zenity).
PROJET="$(cd "$(dirname "$0")/.." && pwd)"
COFFRE="$HOME/.coffre_compta"
DONNEES="$PROJET/donnees"

if mountpoint -q "$DONNEES"; then
    notify-send "Poste comptable" "Le coffre est déjà déverrouillé."
    exit 0
fi

# -extpass : gocryptfs lance ce programme pour obtenir le mot de passe
# (un -extpass par argument, car le titre contient des espaces)
if gocryptfs -extpass zenity -extpass --password -extpass "--title=Coffre du poste comptable" \
             "$COFFRE" "$DONNEES"; then
    notify-send "Poste comptable" "Coffre déverrouillé"
else
    zenity --error --title="Coffre" --text="Mot de passe incorrect (ou annulé).\nClique à nouveau sur l'icône pour réessayer."
fi
