#!/bin/bash
# =====================================================================
#  Installation complète du poste comptable sur le Raspberry Pi
#
#  Usage (depuis le dossier sae103, avec ton compte admin) :
#      sudo bash pi/install.sh
#
#  On peut le relancer sans risque : il met à jour le code et ne recrée
#  pas ce qui existe déjà (compte, coffre...).
# =====================================================================
set -e

if [ "$(id -u)" -ne 0 ]; then
    echo "Lance-le avec sudo :  sudo bash pi/install.sh"
    exit 1
fi

SOURCE="$(cd "$(dirname "$0")/.." && pwd)"   # le dossier sae103 (git)
CIBLE="/opt/poste-comptable"                 # où le code est installé
COMPTE="comptable"                           # compte du comptable, SANS droits admin
MAISON="/home/$COMPTE"
COFFRE="$MAISON/.coffre_compta"              # coffre CHIFFRÉ (illisible sur le disque)
DONNEES="$CIBLE/donnees"                     # coffre DÉCHIFFRÉ (quand il est déverrouillé)
ADMIN="${SUDO_USER:-}"                       # l'admin qui lance l'install (ex. pi)

ETAPE="début"
etape() { ETAPE="$1"; echo; echo "== $1 =="; }
# Si une commande échoue, on dit clairement où (au lieu de s'arrêter en silence)
trap 'echo; echo "!!! ERREUR pendant l étape « $ETAPE » (ligne $LINENO). Installation interrompue."' ERR

# Le coffre est-il ouvert ? (on lit la liste des montages du système sans toucher au dossier :
# root n'a pas le droit d'entrer dans le coffre ouvert par le comptable)
coffre_monte() { awk -v p="$DONNEES" '$2 == p { trouve = 1 } END { exit !trouve }' /proc/self/mounts; }

etape "1. Paquets"
apt-get update
apt-get install -y tesseract-ocr tesseract-ocr-fra python3-pil python3-tk \
    python3-sklearn python3-reportlab gocryptfs rsync gnucash qrencode \
    libnotify-bin xdg-utils ufw unattended-upgrades zenity lxterminal

etape "2. Compte « $COMPTE » sans droits admin"
if ! id "$COMPTE" > /dev/null 2>&1; then
    adduser --disabled-password --gecos "Comptable" "$COMPTE"
    echo "Choisis le mot de passe de SESSION du comptable :"
    until passwd "$COMPTE"; do echo "On recommence."; done
else
    echo "Le compte existe déjà."
fi
# Jamais dans le groupe sudo : il ne peut ni installer, ni modifier le système
deluser "$COMPTE" sudo > /dev/null 2>&1 || true

etape "3. Code installé dans $CIBLE (propriété de root : le comptable ne peut pas le modifier)"
# Coffre ouvert par le comptable = même root ne peut pas y entrer, et la copie planterait.
# On le referme le temps de l'install (il suffira de cliquer à nouveau sur « Deverrouiller »).
if coffre_monte; then
    echo "Le coffre est ouvert : on le referme pendant l'installation."
    umount "$DONNEES" 2> /dev/null || umount -l "$DONNEES"
fi
mkdir -p "$CIBLE"
rsync -a --delete \
    --exclude ".git" --exclude ".idea" --exclude ".venv" --exclude "__pycache__" \
    --exclude "tessdata" --exclude "tickets" --exclude "exports" --exclude "donnees" \
    "$SOURCE/" "$CIBLE/"
# Droits : tout à root, en lecture pour les autres... sauf donnees/ (le coffre)
# et les liens tickets/ exports/ (ils pointent dans le coffre) : on ne les touche pas.
chown root:root "$CIBLE"
chmod 755 "$CIBLE"
for element in "$CIBLE"/* "$CIBLE"/.[!.]*; do
    [ -e "$element" ] || [ -L "$element" ] || continue   # motif sans correspondance
    [ "$element" = "$DONNEES" ] && continue
    [ -L "$element" ] && continue
    chown -R root:root "$element"
    chmod -R u=rwX,go=rX "$element"
done
chmod 755 "$CIBLE"/pi/*.sh
python3 -m compileall -q "$CIBLE/src" || true   # précompile (le comptable ne peut pas écrire dans src)

etape "4. Coffre chiffré (gocryptfs) pour tickets/ et exports/"
if ! coffre_monte; then
    mkdir -p "$DONNEES"
    chown "$COMPTE:$COMPTE" "$DONNEES"
    chmod 700 "$DONNEES"
fi
EMPLACEMENT="$MAISON/.config/poste-comptable/emplacement_coffre"
if [ -f "$EMPLACEMENT" ]; then
    # Le comptable a choisi où est son coffre (ex. sur une clé USB) : surtout ne rien recréer
    echo "Coffre déjà configuré par le comptable : $(cat "$EMPLACEMENT"). On n'y touche pas."
elif [ -f "$COFFRE/gocryptfs.conf" ]; then
    echo "Le coffre existe déjà, on n'y touche pas."
elif [ -n "$ADMIN" ] && [ -f "/home/$ADMIN/.coffre_compta/gocryptfs.conf" ]; then
    # Ancienne installation : le coffre était chez l'admin. On le déplace tel quel
    # (fichiers chiffrés), le mot de passe reste le même.
    echo "Coffre trouvé chez $ADMIN : on le transfère au comptable (même mot de passe)."
    mountpoint -q "$SOURCE/donnees" 2> /dev/null && umount "$SOURCE/donnees" || true
    cp -a "/home/$ADMIN/.coffre_compta" "$COFFRE"
    chown -R "$COMPTE:$COMPTE" "$COFFRE"
    echo "L'ancien coffre est conservé dans /home/$ADMIN/.coffre_compta (à supprimer quand tout marche)."
else
    sudo -u "$COMPTE" mkdir -p "$COFFRE"
    echo
    echo ">>> Choisis le mot de passe du COFFRE (à ne surtout pas oublier : sans lui, données perdues)"
    sudo -u "$COMPTE" gocryptfs -init "$COFFRE"
    echo ">>> Retape-le pour ouvrir le coffre une première fois"
    sudo -u "$COMPTE" gocryptfs "$COFFRE" "$DONNEES"
    sudo -u "$COMPTE" mkdir -p "$DONNEES/tickets/a_traiter" "$DONNEES/tickets/traites" \
                               "$DONNEES/tickets/doublons" "$DONNEES/exports"
    umount "$DONNEES"
fi
# Le code écrit dans tickets/ et exports/... qui pointent en fait dans le coffre
ln -sfn "$DONNEES/tickets" "$CIBLE/tickets"
ln -sfn "$DONNEES/exports" "$CIBLE/exports"

etape "5. Serveur web au démarrage (systemd, port 80, tourne en tant que $COMPTE)"
sed -e "s|__PROJET__|$CIBLE|g" -e "s|__USER__|$COMPTE|g" \
    "$CIBLE/pi/compta-serveur.service" > /etc/systemd/system/compta-serveur.service
systemctl daemon-reload
systemctl enable compta-serveur.service
systemctl restart compta-serveur.service

etape "6. Bureau du comptable : icônes + surveillant lancé à l'ouverture de session"
# On fixe le nom du dossier Bureau (sinon il peut s'appeler Desktop ou Bureau selon la langue)
sudo -u "$COMPTE" mkdir -p "$MAISON/.config/autostart" "$MAISON/.config/libfm" "$MAISON/Desktop"
if [ ! -f "$MAISON/.config/user-dirs.dirs" ]; then
    echo 'XDG_DESKTOP_DIR="$HOME/Desktop"' > "$MAISON/.config/user-dirs.dirs"
fi
# Double-clic sur une icône = la lancer directement (sans la question « Exécuter ? »)
LIBFM="$MAISON/.config/libfm/libfm.conf"
if [ ! -f "$LIBFM" ]; then
    printf "[config]\nquick_exec=1\n" > "$LIBFM"
elif grep -q "^quick_exec=" "$LIBFM"; then
    sed -i "s/^quick_exec=.*/quick_exec=1/" "$LIBFM"
else
    sed -i "/^\[config\]/a quick_exec=1" "$LIBFM"
fi
# Si une icône a besoin d'un terminal, utiliser celui du Pi (xterm n'est pas installé)
if grep -q "^terminal=" "$LIBFM"; then
    sed -i "s|^terminal=.*|terminal=lxterminal -e %s|" "$LIBFM"
else
    sed -i "/^\[config\]/a terminal=lxterminal -e %s" "$LIBFM"
fi
# Clavier : même disposition que le compte admin (elle est enregistrée par utilisateur)
if [ -n "$ADMIN" ] && [ "$ADMIN" != "root" ]; then
    # Bureau labwc (Raspberry Pi OS récent) : lignes XKB_DEFAULT_... dans ~/.config/labwc/environment
    ENV_ADMIN="/home/$ADMIN/.config/labwc/environment"
    ENV_COMPTA="$MAISON/.config/labwc/environment"
    if [ -f "$ENV_ADMIN" ] && grep -q "^XKB_" "$ENV_ADMIN"; then
        mkdir -p "$MAISON/.config/labwc"
        touch "$ENV_COMPTA"
        sed -i "/^XKB_/d" "$ENV_COMPTA"
        grep "^XKB_" "$ENV_ADMIN" >> "$ENV_COMPTA"
        echo "Clavier (labwc) copié depuis $ADMIN : $(grep '^XKB_DEFAULT_LAYOUT' "$ENV_ADMIN")"
    fi
    # Bureau wayfire (version un peu plus ancienne) : xkb_... dans la section [input] de ~/.config/wayfire.ini
    INI_ADMIN="/home/$ADMIN/.config/wayfire.ini"
    INI_COMPTA="$MAISON/.config/wayfire.ini"
    if [ -f "$INI_ADMIN" ] && grep -q "^xkb_" "$INI_ADMIN"; then
        [ -f "$INI_COMPTA" ] || printf "[input]\n" > "$INI_COMPTA"
        grep -q "^\[input\]" "$INI_COMPTA" || printf "\n[input]\n" >> "$INI_COMPTA"
        sed -i "/^xkb_/d" "$INI_COMPTA"
        grep "^xkb_" "$INI_ADMIN" | while read -r ligne; do
            sed -i "/^\[input\]/a $ligne" "$INI_COMPTA"
        done
        echo "Clavier (wayfire) copié depuis $ADMIN : $(grep '^xkb_layout' "$INI_ADMIN")"
    fi
fi
sed "s|__PROJET__|$CIBLE|g" "$CIBLE/pi/surveillant.desktop" > "$MAISON/.config/autostart/surveillant.desktop"
# QR code vers l'IP du Pi, refait à chaque ouverture de session (et si l'IP change)
sed "s|__PROJET__|$CIBLE|g" "$CIBLE/pi/qr_code.desktop" > "$MAISON/.config/autostart/qr_code.desktop"
for f in "$CIBLE"/pi/bureau/*.desktop "$CIBLE"/pi/securite_bureau/*.desktop; do
    cible="$MAISON/Desktop/$(basename "$f")"
    sed "s|__PROJET__|$CIBLE|g" "$f" > "$cible"
    chmod 755 "$cible"
done
chown -R "$COMPTE:$COMPTE" "$MAISON/.config" "$MAISON/Desktop"

etape "7. Sauvegarde automatique du coffre toutes les heures (cron du comptable)"
( crontab -u "$COMPTE" -l 2> /dev/null | grep -v sauvegarde.sh ; \
  echo "0 * * * * $CIBLE/pi/sauvegarde.sh >> $MAISON/sauvegarde.log 2>&1" ) | crontab -u "$COMPTE" -

etape "8. Pare-feu (ufw) : tout est bloqué sauf le site d'envoi"
configurer_parefeu() {
    # Chaque commande est suivie de "|| return 1" : à la première erreur on sort de la fonction.
    # Commentaires ufw SANS apostrophe ni accent : ufw les refuse (c'était la cause du plantage).
    ufw --force reset > /dev/null                                            || return 1
    ufw default deny incoming                                                || return 1
    ufw default allow outgoing                                               || return 1
    ufw allow 80/tcp comment "site envoi tickets"                      || return 1
    ufw allow 5353/udp comment "mDNS pour compta.local"     || return 1
    if systemctl is-enabled ssh > /dev/null 2>&1; then
        ufw limit 22/tcp comment "SSH admin" || return 1
    fi
    ufw --force enable                                                       || return 1
    ufw status verbose
}
PAREFEU_OK=1
if ! configurer_parefeu; then
    # Pas bloquant : on continue l'installation, mais on prévient bien
    PAREFEU_OK=0
    echo "!!! Le pare-feu n'a pas pu être activé (voir le message juste au-dessus)."
    echo "!!! Souvent : noyau mis à jour sans redémarrage. Fais « sudo reboot » puis relance l'install."
fi

etape "9. Mises à jour de sécurité automatiques, la nuit"
cat > /etc/apt/apt.conf.d/20auto-upgrades <<'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
APT::Periodic::AutocleanInterval "7";
EOF
# Par défaut seuls les paquets Debian sont mis à jour : on ajoute ceux de Raspberry Pi
cat > /etc/apt/apt.conf.d/51unattended-upgrades-raspberrypi <<'EOF'
Unattended-Upgrade::Origins-Pattern {
        "origin=Raspberry Pi Foundation,codename=${distro_codename},label=Raspberry Pi Foundation";
};
EOF
# Installation vers 3 h du matin (au lieu de « n'importe quand dans la journée »)
mkdir -p /etc/systemd/system/apt-daily-upgrade.timer.d
cat > /etc/systemd/system/apt-daily-upgrade.timer.d/nuit.conf <<'EOF'
[Timer]
OnCalendar=
OnCalendar=*-*-* 03:00
RandomizedDelaySec=30m
EOF
systemctl daemon-reload
systemctl enable --now apt-daily.timer apt-daily-upgrade.timer

etape "10. Nom réseau compta.local + bureau avec écran de connexion"
raspi-config nonint do_hostname compta
raspi-config nonint do_boot_behaviour B3   # pas de connexion automatique : mot de passe obligatoire

etape "11. Nettoyage de l'ancienne installation (dans le compte de $ADMIN)"
if [ -n "$ADMIN" ] && [ "$ADMIN" != "root" ] && [ "$ADMIN" != "$COMPTE" ]; then
    ANCIEN="/home/$ADMIN"
    rm -f "$ANCIEN/.config/autostart/surveillant.desktop"
    for f in a_traiter.desktop rapport.desktop scanner.desktop deverrouiller.desktop \
             sauvegarder.desktop QR_envoi_ticket.png; do
        rm -f "$ANCIEN/Desktop/$f"
    done
    ( crontab -u "$ADMIN" -l 2> /dev/null | grep -v sauvegarde.sh ) | crontab -u "$ADMIN" - || true
fi

echo
echo "=============================================================="
if [ "$PAREFEU_OK" -eq 0 ]; then
    echo " ATTENTION : pare-feu NON activé. Après le reboot, relance l'install."
fi
echo " Terminé ! Redémarre le Pi :  sudo reboot"
echo " (le coffre est fermé : il faudra recliquer sur « Deverrouiller le coffre »)"
echo " Puis connecte-toi avec le compte « $COMPTE »."
echo " 1. Double-clic sur « Deverrouiller le coffre »"
echo " 2. Sur le téléphone (même Wi-Fi) : scanner le QR code du bureau"
echo "    (ou taper l'adresse écrite dans Adresse_envoi.txt)"
echo "=============================================================="
