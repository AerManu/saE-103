#!/bin/bash
# Lancé à l'ouverture de session du comptable.
# Met sur le bureau un QR code vers l'adresse IP ACTUELLE du Pi (http://172.20.10.x ...)
# et le refait tout seul quand l'IP change (changement de Wi-Fi, partage de connexion qui se reconnecte...).
BUREAU="$HOME/Desktop"
QR="$BUREAU/QR_envoi_ticket.png"
TEXTE="$BUREAU/Adresse_envoi.txt"
ANCIENNE=""

# Une seule copie du script à la fois (sinon deux boucles se battent pour le même fichier)
exec 9> "/tmp/qr_code_$(id -u).verrou"
flock -n 9 || exit 0

adresse_ip() {
    # IP de la carte réseau qui sert VRAIMENT à sortir (celle du Wi-Fi actuel).
    # "ip route get" demande au Pi : « pour joindre 1.1.1.1, tu passes par où, avec quelle adresse ? »
    # (rien n'est envoyé sur le réseau). Le mot après "src" est notre IP.
    ip -4 route get 1.1.1.1 2> /dev/null | awk '{for (i = 1; i < NF; i++) if ($i == "src") { print $(i+1); exit }}'
}

while true; do
    IP="$(adresse_ip)"
    # Pas de route vers internet (Wi-Fi sans box, partage coupé) : on prend la première IPv4
    if [ -z "$IP" ]; then
        IP="$(hostname -I | tr ' ' '\n' | grep -m1 -E '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$')"
    fi
    if [ -n "$IP" ] && [ "$IP" != "$ANCIENNE" ]; then
        # On écrit un NOUVEAU fichier puis on remplace l'ancien : le bureau voit un fichier
        # neuf et redessine l'icône (sinon il peut garder l'ancienne image en cache)
        if qrencode -s 10 -o "$QR.tmp" "http://$IP"; then
            rm -f "$QR"
            mv "$QR.tmp" "$QR"
            printf "Adresse pour envoyer les tickets depuis le téléphone : http://%s\n(ou http://compta.local sur un téléphone récent)\nMise à jour : %s\n" \
                "$IP" "$(date '+%d/%m/%Y %H:%M')" > "$TEXTE"
            notify-send "Poste comptable" "Nouvelle adresse d'envoi des tickets : http://$IP"
            ANCIENNE="$IP"
        fi
    fi
    sleep 10   # on revérifie toutes les 10 secondes
done
