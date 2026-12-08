#!/bin/bash
# Copie le coffre CHIFFRE vers la sauvegarde : meme si la cle USB est volee,
# les fichiers restent illisibles sans le mot de passe.
COFFRE="$HOME/.coffre_compta"
MOI="$(id -un)"   # $USER n'est pas toujours défini quand cron lance le script

# Cle USB nommee SAUVEGARDE si elle est branchee, sinon un dossier local
if [ -d "/media/$MOI/SAUVEGARDE" ]; then
    DEST="/media/$MOI/SAUVEGARDE/compta"
else
    DEST="$HOME/sauvegarde_compta"
fi
mkdir -p "$DEST"

# -a : garde dates et droits   --delete : miroir exact
rsync -a --delete "$COFFRE/" "$DEST/"
echo "$(date '+%d/%m/%Y %H:%M') sauvegarde OK vers $DEST"
