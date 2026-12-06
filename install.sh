#!/bin/sh
# VTLOlit3r — install on Linux / macOS / Android (Termux)
set -e
REPO="https://github.com/VTLO/VTLOlit3r"
DEST="${VTLOLIT3R_HOME:-$HOME/.vtlolit3r}"
BIN="${PREFIX:-$HOME/.local}/bin"
[ -n "$PREFIX" ] && [ -d "$PREFIX/bin" ] && BIN="$PREFIX/bin"

command -v python3 >/dev/null 2>&1 || { echo "Python 3.8+ is required"; exit 1; }
command -v git >/dev/null 2>&1 || { echo "git is required"; exit 1; }

if [ -d "$DEST/.git" ]; then git -C "$DEST" pull --ff-only; else git clone --depth 1 "$REPO" "$DEST"; fi
mkdir -p "$BIN"
cat > "$BIN/vtlolit3r" <<WRAP
#!/bin/sh
PYTHONPATH="$DEST" exec python3 -m vtlolit3r "\$@"
WRAP
chmod +x "$BIN/vtlolit3r"
"$BIN/vtlolit3r" integrate || true
echo "✔ VTLOlit3r installed: run \"vtlolit3r\""
case ":$PATH:" in *":$BIN:"*) ;; *) echo "Add $BIN to your PATH." ;; esac
