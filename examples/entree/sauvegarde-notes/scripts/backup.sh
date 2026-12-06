#!/usr/bin/env bash
# Crée une archive tar.gz datée d'un dossier
# Usage: backup.sh <source> <destination>
set -euo pipefail

SRC="${1:?dossier source requis}"
DEST="${2:-$HOME/backups}"
STAMP=$(date +%Y%m%d-%H%M)

# Préparer le dossier de destination
mkdir -p "$DEST"

# Créer l'archive compressée
tar -czf "$DEST/notes-$STAMP.tar.gz" -C "$SRC" .

# Contrôler que l'archive est lisible
tar -tzf "$DEST/notes-$STAMP.tar.gz" > /dev/null
echo "OK: $DEST/notes-$STAMP.tar.gz"
