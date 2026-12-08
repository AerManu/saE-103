#!/bin/bash
# Lancé à l'ouverture de session du comptable.
# Met sur le bureau un QR code vers l'adresse IP ACTUELLE du Pi (http://172.20.10.x ...)
# et le refait tout seul si l'IP change (ex. partage de connexion qui se reconnecte).
BUREAU="$HOME/Desktop"
QR="$BUREAU/QR_envoi_ticket.png"
TEXTE="$BUREAU/Adresse_envoi.txt"
ANCIENNE=""

while true; do
    # hostname -I (i MAJUSCULE) = les vraies adresses réseau ; on garde la première IPv4
    IP="$(hostname -I | tr ' ' '\n' | grep -m1 -E '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$')"
    if [ -n "$IP" ] && [ "$IP" != "$ANCIENNE" ]; then
        qrencode -s 10 -o "$QR" "http://$IP"
        echo "Adresse pour envoyer les tickets depuis le téléphone : http://$IP" > "$TEXTE"
        notify-send "Poste comptable" "Adresse d'envoi des tickets : http://$IP"
        ANCIENNE="$IP"
    fi
    sleep 30   # on revérifie toutes les 30 secondes
done
