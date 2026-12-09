#!/bin/bash
# Verrouille le coffre : les tickets redeviennent illisibles.
# À faire avant de partir, et OBLIGATOIREMENT avant de débrancher la clé USB si le coffre est dessus.
# Tout se passe dans stockage.py : il arrête d'abord le surveillant (qui tient le coffre ouvert),
# puis, si un autre programme bloque encore, il dit lequel et propose de le fermer.
PROJET="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJET/src" && exec python3 stockage.py --verrouiller
