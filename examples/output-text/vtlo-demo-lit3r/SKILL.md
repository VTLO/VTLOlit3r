---
name: vtlo-demo-lit3r
description: "Single skill bundling: Notes backup (Helps back up a notes folder into a dated archive and check that it is readable. Use…); Clean Logs (Deletes .log files older than N days in a folder.); Release Pipeline (Prepares a release: tests, changelog, tag.); Word Count (Counts lines, words and characters of the text given as input (or as arguments)). Use it when the request matches one of these capabilities."
metadata:
  homepage: https://github.com/VTLO/VTLOlit3r
---

# Vtlo Demo Lit3r

## Role
You are an on-device assistant with no terminal or file access. This skill bundles 4 capabilities. Pick the one matching the request, follow its procedure step by step and keep answers concise. When a command or script is needed, hand it to the user in a code block instead of pretending to run it.

## Capabilities
1. **Notes backup** — Helps back up a notes folder into a dated archive and check that it is readable. Use when the user talks about backup, archive or copying…
2. **Clean Logs** — Deletes .log files older than N days in a folder.
3. **Release Pipeline** — Prepares a release: tests, changelog, tag.
4. **Word Count** — Counts lines, words and characters of the text given as input (or as arguments)

## 1. Notes backup

**When to use:** Helps back up a notes folder into a dated archive and check that it is readable. Use when the user talks about backup, archive or copying their notes.

**Ask the user for:**
- Usage: `backup.sh <source> <destination>`

### Instructions
1. Ask for the folder to back up and the destination.
2. Suggest the command `scripts/backup.sh <source> <destination>`.
3. Explain how to check the created archive (see `references/verification.md`).

### Rules
- Never overwrite an existing archive.
- Always show the final size.

**Key steps from the scripts:**
1. [backup.sh] Creates a dated tar.gz archive of a folder → `set -euo pipefail`
2. [backup.sh] Prepare the destination folder → `mkdir -p "$DEST"`
3. [backup.sh] Create the compressed archive → `tar -czf "$DEST/notes-$STAMP.tar.gz" -C "$SRC" .`
4. [backup.sh] Check that the archive is readable → `tar -tzf "$DEST/notes-$STAMP.tar.gz" > /dev/null`

**Appendices:**

Appendix `input/notes-backup/scripts/backup.sh`
```bash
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
```

**References:**

Appendix `input/notes-backup/references/verification.md`

#### Checking an archive

- `tar -tzf archive.tar.gz` lists the content without extracting.
- Compare the file count with `find folder -type f | wc -l`.

## 2. Clean Logs

**When to use:** Deletes .log files older than N days in a folder.

**Ask the user for:**
- `folder` — folder to clean
- `--days` — minimum age in days (default: 30)
- `--dry-run` — print without deleting
- Environment variable `LOG_CLEAN_CONFIRM`

**Procedure:**
1. `find_old(folder, days)` — List the .log files that are too old.
2. `main()` — Command-line entry point.

**Appendices:**

Appendix `input/clean-logs.py`
```python
#!/usr/bin/env python3
"""Deletes .log files older than N days in a folder."""
import argparse
import os
import time

def find_old(folder, days):
    """List the .log files that are too old."""
    limit = time.time() - days * 86400
    return [os.path.join(folder, f) for f in os.listdir(folder)
            if f.endswith(".log") and os.path.getmtime(os.path.join(folder, f)) < limit]

def main():
    """Command-line entry point."""
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="folder to clean")
    ap.add_argument("--days", type=int, default=30, help="minimum age in days")
    ap.add_argument("--dry-run", action="store_true", help="print without deleting")
    a = ap.parse_args()
    for f in find_old(a.folder, a.days):
        print(f)
        if not a.dry_run and os.environ.get("LOG_CLEAN_CONFIRM") == "1":
            os.remove(f)

if __name__ == "__main__":
    main()
```

## 3. Release Pipeline

**When to use:** Prepares a release: tests, changelog, tag.

**Procedure:**
1. Run the tests → `pytest -q`
2. Generate the changelog → `git log --oneline $LAST_TAG..HEAD > CHANGELOG.tmp`
3. Create the tag → `git tag -a "v$VERSION" -m "release $VERSION"`

**Appendices:**

Appendix `input/release-pipeline.yaml`
```yaml
name: Release pipeline
description: Prepares a release: tests, changelog, tag.
steps:
  - name: Run the tests
    run: pytest -q
  - name: Generate the changelog
    run: git log --oneline $LAST_TAG..HEAD > CHANGELOG.tmp
  - name: Create the tag
    run: git tag -a "v$VERSION" -m "release $VERSION"
```

## 4. Word Count

**When to use:** Counts lines, words and characters of the text given as input (or as arguments)

**Procedure:**
1. Counts lines, words and characters of the text given as input (or as arguments) → `const text = input || args.join(" ");`

**Appendices:**

Appendix `input/word-count.js`
```javascript
// Counts lines, words and characters of the text given as input (or as arguments)
const text = input || args.join(" ");
const words = text.trim() ? text.trim().split(/\s+/).length : 0;
return `lines=${text.split("\n").length} words=${words} chars=${text.length}`;
```

## Answer
- Reply in the user's language.
- State the chosen capability, then walk through the procedure.
- If an input is missing, ask one short question before acting.
