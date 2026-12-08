#!/bin/bash
# Copie le coffre CHIFFRE vers la sauvegarde : meme si la cle USB est volee,
# les fichiers restent illisibles sans le mot de passe.
# Où est le coffre ? (choisi avec « Emplacement du coffre », sinon sur le Pi)
COFFRE="$(cat "$HOME/.config/poste-comptable/emplacement_coffre" 2> /dev/null)"
COFFRE="${COFFRE:-$HOME/.coffre_compta}"
MOI="$(id -un)"   # $USER n'est pas toujours défini quand cron lance le script

if [ ! -f "$COFFRE/gocryptfs.conf" ]; then
    echo "$(date '+%d/%m/%Y %H:%M') coffre introuvable ($COFFRE) : cle USB debranchee ? Sauvegarde sautee."
    exit 0
fi

# Cle USB nommee SAUVEGARDE si elle est branchee, sinon un dossier local
if [ -d "/media/$MOI/SAUVEGARDE" ]; then
    DEST="/media/$MOI/SAUVEGARDE/compta"
else
    DEST="$HOME/sauvegarde_compta"
fi
# On ne sauvegarde pas un coffre dans lui-même (coffre deja sur la cle SAUVEGARDE)
case "$COFFRE" in
    "/media/$MOI/SAUVEGARDE"/*) DEST="$HOME/sauvegarde_compta" ;;
esac
mkdir -p "$DEST"

# -rt : copie dossiers + dates (pas les droits : une cle USB FAT/exFAT ne les gere pas)
# --delete : miroir exact
rsync -rt --delete "$COFFRE/" "$DEST/"
echo "$(date '+%d/%m/%Y %H:%M') sauvegarde OK vers $DEST"
