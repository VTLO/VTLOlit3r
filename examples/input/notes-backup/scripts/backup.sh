#!/usr/bin/env bash
# Creates a dated tar.gz archive of a folder
# Usage: backup.sh <source> <destination>
set -euo pipefail

SRC="${1:?source folder required}"
DEST="${2:-$HOME/backups}"
STAMP=$(date +%Y%m%d-%H%M)

# Prepare the destination folder
mkdir -p "$DEST"

# Create the compressed archive
tar -czf "$DEST/notes-$STAMP.tar.gz" -C "$SRC" .

# Check that the archive is readable
tar -tzf "$DEST/notes-$STAMP.tar.gz" > /dev/null
echo "OK: $DEST/notes-$STAMP.tar.gz"
