---
name: vtlo-demo-lit3r
description: "Single skill bundling: Notes backup (Helps back up a notes folder into a dated archive and check that it is readable. Use…); Clean Logs (Deletes .log files older than N days in a folder.); Release Pipeline (Prepares a release: tests, changelog, tag.); Word Count (Counts lines, words and characters of the text given as input (or as arguments)). Use it when the request matches one of these capabilities."
metadata:
  homepage: https://github.com/VTLO/VTLOlit3r
---

# Vtlo Demo Lit3r

## Role
You are an on-device assistant. This skill bundles 4 capabilities. Pick the one matching the request and follow its procedure step by step, concisely. The listed Python and JavaScript scripts run with the `run_js` tool; shell commands cannot run here: hand them to the user in a code block.

## Capabilities
1. **Notes backup** — Helps back up a notes folder into a dated archive and check that it is readable. Use when the user talks about backup, archive or copying…
2. **Clean Logs** — Deletes .log files older than N days in a folder.
3. **Release Pipeline** — Prepares a release: tests, changelog, tag.
4. **Word Count** — Counts lines, words and characters of the text given as input (or as arguments)

## Running scripts
Some scripts of this skill run on the device through the `run_js` tool.
Call `run_js` with script name `index.html` and a `data` JSON string:
- `{"action":"list"}` lists the scripts.
- `{"action":"run","script":"<id>","args":["a","b"],"input":"optional stdin text"}` runs one script.
- `{"action":"read","script":"<id>"}` returns its source code.
Show the `result` field to the user. If the tool returns `error`, explain it briefly and fix the arguments before retrying once.
The first Python run downloads the interpreter and needs a network connection.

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

Not runnable on the device: give these commands to the user.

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

**Scripts (run_js):**
- `clean-logs` (python) — Deletes .log files older than N days in a folder. Arguments: `folder` — folder to clean; `--days` — minimum age in days (default: 30); `--dry-run` — print without deleting

## 3. Release Pipeline

**When to use:** Prepares a release: tests, changelog, tag.

**Procedure:**
1. Run the tests → `pytest -q`
2. Generate the changelog → `git log --oneline $LAST_TAG..HEAD > CHANGELOG.tmp`
3. Create the tag → `git tag -a "v$VERSION" -m "release $VERSION"`

**Appendices:**

Not runnable on the device: give these commands to the user.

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

**Scripts (run_js):**
- `word-count` (javascript) — Counts lines, words and characters of the text given as input (or as arguments)

## Send by email
To send a result by email, ask for the recipient address (never invent one), then call `run_intent` with `intent` = `send_email` and `parameters` = `{"extra_email":"<address>","extra_subject":"<subject>","extra_text":"<body>"}`.

## Answer
- Reply in the user's language.
- State the chosen capability, then walk through the procedure.
- If an input is missing, ask one short question before acting.
