#!/usr/bin/env bash
# Lanceur pour Linux (Debian / Ubuntu / Kali).
# Dans un terminal, dans ce dossier :   bash *.sh
# (ou une fois pour toutes :  chmod +x *.sh  puis double-clic / ./<nom>.sh )
cd "$(dirname "$(readlink -f "$0")")" || exit 1
PY=$(command -v python3 || command -v python)
if [ -z "$PY" ]; then
  echo "Python 3 n'est pas installé.  Installe-le :  sudo apt install python3"
  read -r -p "Entrée pour fermer…" _
  exit 1
fi
exec "$PY" "__MAIN__" "$@"
