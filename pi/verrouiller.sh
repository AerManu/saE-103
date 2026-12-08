#!/bin/bash
# Verrouille le coffre : les tickets redeviennent illisibles.
# À faire avant de partir, et OBLIGATOIREMENT avant de débrancher la clé USB si le coffre est dessus.
PROJET="$(cd "$(dirname "$0")/.." && pwd)"
DONNEES="$PROJET/donnees"

if ! mountpoint -q "$DONNEES"; then
    notify-send "Poste comptable" "Le coffre est déjà verrouillé."
    exit 0
fi

if fusermount3 -u "$DONNEES" 2> /dev/null || fusermount -u "$DONNEES" 2> /dev/null; then
    sync   # tout est bien écrit (utile si le coffre est sur une clé USB)
    notify-send "Poste comptable" "Coffre verrouillé. Tu peux débrancher la clé USB."
else
    zenity --error --title="Coffre" --text="Impossible de verrouiller : un fichier du coffre est encore ouvert.\nFerme les fenêtres (rapport PDF, dossier de photos...) puis réessaie."
fi
