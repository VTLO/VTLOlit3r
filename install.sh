#!/bin/sh
# VTLOlit3r — installation Linux / macOS / Android (Termux)
set -e
REPO="https://github.com/VTLO/VTLOlit3r"
DEST="${VTLOLIT3R_HOME:-$HOME/.vtlolit3r}"
BIN="${PREFIX:-$HOME/.local}/bin"
[ -n "$PREFIX" ] && [ -d "$PREFIX/bin" ] && BIN="$PREFIX/bin"

command -v python3 >/dev/null 2>&1 || { echo "Python 3.8+ requis"; exit 1; }
command -v git >/dev/null 2>&1 || { echo "git requis"; exit 1; }

if [ -d "$DEST/.git" ]; then git -C "$DEST" pull --ff-only; else git clone --depth 1 "$REPO" "$DEST"; fi
mkdir -p "$BIN"
cat > "$BIN/vtlolit3r" <<WRAP
#!/bin/sh
PYTHONPATH="$DEST" exec python3 -m vtlolit3r "\$@"
WRAP
chmod +x "$BIN/vtlolit3r"
"$BIN/vtlolit3r" integrer || true
echo "✔ VTLOlit3r installé : lance « vtlolit3r »"
case ":$PATH:" in *":$BIN:"*) ;; *) echo "Ajoute $BIN à ton PATH." ;; esac
