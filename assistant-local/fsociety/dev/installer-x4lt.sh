#!/usr/bin/env bash
# Installeur X4LT pour Linux (Debian / Ubuntu / Kali).
# À lancer UNE SEULE FOIS :   bash installer-x4lt.sh
# Ensuite, pour ouvrir X4LT, tape juste :   x4lt
set -e

echo
echo "  ── Installation de X4LT ──"
echo

# Python présent ?
if ! command -v python3 >/dev/null 2>&1; then
  echo "  Python 3 manque. Installe-le puis relance :   sudo apt install -y python3"
  exit 1
fi

# 1) trouver X4LT : d'abord le zip, sinon un dossier déjà décompressé
ZIP=$(find "$HOME" -iname "X4LT_linux*.zip" 2>/dev/null | head -1)
DST="$HOME/x4lt"

if [ -n "$ZIP" ]; then
  echo "  Zip trouvé : $ZIP"
  rm -rf "$DST"; mkdir -p "$DST"
  unzip -oq "$ZIP" -d "$DST"
  echo "  Décompressé dans : $DST"
elif [ -f "$DST/X4LT.py" ]; then
  echo "  Déjà présent dans : $DST"
else
  FOUND=$(find "$HOME" -name "X4LT.py" 2>/dev/null | head -1)
  if [ -n "$FOUND" ]; then
    DST=$(dirname "$FOUND")
    echo "  X4LT trouvé dans : $DST"
  else
    echo
    echo "  !! Je ne trouve pas X4LT sur cette machine."
    echo "     Télécharge d'abord  X4LT_linux.zip  ICI (sur Kali), puis relance ce script."
    exit 1
  fi
fi

# 2) créer la commande "x4lt"
mkdir -p "$HOME/.local/bin"
cat > "$HOME/.local/bin/x4lt" <<EOF
#!/usr/bin/env bash
cd "$DST" && exec python3 X4LT.py "\$@"
EOF
chmod +x "$HOME/.local/bin/x4lt"

# 3) s'assurer que ~/.local/bin est dans le PATH (zsh de Kali + bash)
LIGNE='export PATH="$HOME/.local/bin:$PATH"'
for RC in "$HOME/.zshrc" "$HOME/.bashrc"; do
  if [ -f "$RC" ] && ! grep -qF "$LIGNE" "$RC"; then
    echo "$LIGNE" >> "$RC"
  fi
done

echo
echo "  ✅ Terminé. Pour ouvrir X4LT, tape :    x4lt"
echo "     (si ça dit « command not found » : ferme ce terminal, rouvres-en un,"
echo "      ou lance directement   ~/.local/bin/x4lt )"
echo
# 4) lancer tout de suite
exec "$HOME/.local/bin/x4lt"
