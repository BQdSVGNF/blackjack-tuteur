#!/usr/bin/env bash
# Lanceur du PANEL ADMIN X4LT pour Linux.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
PY=$(command -v python3 || command -v python)
if [ -z "$PY" ]; then
  echo "Python 3 n'est pas installé.  Installe-le :  sudo apt install python3"
  read -r -p "Entrée pour fermer…" _
  exit 1
fi
if [ ! -f "donnees/cle_privee.txt" ]; then
  echo
  echo "  !!  Ta cle privee est absente (donnees/cle_privee.txt)."
  echo "      Copie le fichier  donnees/cle_privee.txt  de ton panel Windows ICI,"
  echo "      dans le dossier  donnees/  a cote de ce script, PUIS relance."
  echo
  echo "      Sans ca, le panel creerait une NOUVELLE cle, incompatible avec les"
  echo "      X4LT deja distribues (il faudrait tout renvoyer). On s'arrete donc ici."
  echo
  read -r -p "Entrée pour fermer…" _
  exit 1
fi
exec "$PY" panel.py "$@"
