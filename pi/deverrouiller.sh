#!/bin/bash
# Deverrouille le coffre (demande le mot de passe). Lance par l'icone du bureau.
PROJET="$(cd "$(dirname "$0")/.." && pwd)"
COFFRE="$HOME/.coffre_compta"
DONNEES="$PROJET/donnees"

if mountpoint -q "$DONNEES"; then
    echo "Le coffre est deja deverrouille."
else
    gocryptfs "$COFFRE" "$DONNEES" && notify-send "Poste comptable" "Coffre deverrouille"
fi
sleep 2
