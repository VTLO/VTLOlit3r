<p align="center"><img src="docs/banner.svg" alt="VTLOlit3r" width="100%"></p>

# VTLOlit3r

**One skill, a single `SKILL.md`, ready for Google AI Edge Gallery.**

VTLOlit3r rewrites any skill (`SKILL.md`, `.sh` / `.py` / `.ps1` / `.js` scripts, `.yaml` / `.json` workflows…) into **one single `SKILL.md` file** compliant with the *Agent Skills* format of Google AI Edge Gallery. Several skills can be merged into one.

Same idea as [VTLO_REcod3r](https://github.com/VTLO/VTLO_REcod3r): dependency-free Python, a local web interface, free selection of files and folders, no AI needed to convert.

## Install

Linux / macOS / Android (Termux):

```sh
curl -fsSL https://raw.githubusercontent.com/VTLO/VTLOlit3r/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/VTLO/VTLOlit3r/main/install.ps1 | iex
```

From source: `git clone https://github.com/VTLO/VTLOlit3r && cd VTLOlit3r && python3 -m vtlolit3r`
(or `pipx install git+https://github.com/VTLO/VTLOlit3r`). Python 3.8+ and git are enough.

## Launch

```sh
vtlolit3r
```

The interface opens in the browser (`127.0.0.1`, random token) and **the user guide is shown at every launch**, in the interface and in the terminal. The "?" on the device reopens it at any time.

1. **Sources**: global scan (on demand), files, folder, `.zip`, a path on the machine with a built-in browser, or pasted text.
2. **Skill Rack**: a yellow button = skill included; **S** opens its files so you can untick some.
3. **Settings**: final folder name, target size (knob), language, code appendices.
4. **SKILL.md**: editable preview, live compliance check, copy / download / save.

## Terminal

```sh
vtlolit3r scan                                   # skills found on this machine
vtlolit3r convert examples/input -n my-skill     # merge into ./output/my-skill/SKILL.md
vtlolit3r convert ./skill --budget 4000 --code short --lang fr
vtlolit3r convert ./skills -n my-skill --runtime run-js --email-intent   # runnable skill
vtlolit3r lint output/my-skill/SKILL.md          # compliance check
vtlolit3r guide                                  # print the user guide
vtlolit3r integrate                              # add /vtlolit3r to detected agent tools (agy, gemini, codex)
```

`convert` options: `-n` name, `-o` output, `--only a,b` pick skills, `--description`, `--budget` (characters, 0 = unlimited), `--code auto|full|short|none`, `--lang en|fr`, `--runtime text|run-js`, `--email-intent`, `--homepage` / `--no-homepage`. `web` options: `--port`, `--no-browser`, `--window` (needs `pywebview`).

## Two kinds of skill

| | Text skill (default) | Runnable skill (`--runtime run-js`) |
|---|---|---|
| Output | one `SKILL.md` | `SKILL.md` + `scripts/index.html` |
| Scripts | embedded as instructions and appendices | Python and JavaScript scripts **run on the device** through `run_js` |
| Hosting | any | URL import needs real web hosting (GitHub Pages with `.nojekyll`, Cloudflare Pages); local import works with `adb push` |

In runnable mode `scripts/index.html` defines `window['ai_edge_gallery_get_result']`, the entry point Gallery calls for JS skills: it takes the `data` JSON string and returns a JSON string with `result` or `error`. `SKILL.md` stays short: it lists each script by id and tells the model how to call `run_js` with script name `index.html` and `data` such as `{"action":"run","script":"clean-logs","args":["/sdcard/logs","--days","7"]}`. Actions: `list`, `run`, `read`.

- **JavaScript** (`.js`, `.mjs`) runs natively in the webview as the body of an async function with `args`, `input`, `console` and `process.argv` available; `return` a value to output it.
- **Python** (`.py`) runs through [Pyodide](https://pyodide.org) loaded from a CDN on first use (network needed); `sys.argv`, stdin, stdout and stderr are wired, imports are resolved automatically when Pyodide ships the package.
- **Shell, PowerShell, yaml, json** cannot run in the webview: they stay in `SKILL.md` as steps and commands to hand to the user.
- **`--email-intent`** adds the documented `run_intent` action `send_email` (`extra_email`, `extra_subject`, `extra_text`) so the model can offer to email a result. Only intents documented in the Gallery skills guide are generated.

Output is capped at 6000 characters and a run is stopped after 60 seconds.

## What the tool produces

A `<name>/SKILL.md` folder:

- frontmatter with `name` (kebab-case, identical to the folder) and a one-line `description` (≤ 1024 chars), optional `metadata.homepage`;
- a role suited to an on-device model with no terminal, an index of capabilities, then one section per skill: when to use it, inputs to ask for, procedure, key steps extracted from the scripts, code appendices;
- text skill: scripts, yaml and references **embedded in the file** (no external `scripts/` folder), condensed to fit the target size; runnable skill: runnable scripts moved to `scripts/index.html`, the rest embedded.

The compliance check covers: frontmatter, name, description, code fences, size, line endings, references to files that are not embedded, and for runnable skills the `ai_edge_gallery_get_result` entry point, the `run_js` instructions, the script registry and the intents used.

## Import into AI Edge Gallery

- **File**: copy the folder to the phone (`adb push`), then *Skills → Manage → Import local skill*.
- **URL**: host the folder on GitHub Pages (with an empty `.nojekyll` file at the root, written next to the skill folder by `--runtime run-js`) or Cloudflare Pages and paste the `SKILL.md` address. Raw GitHub URLs serve text/plain and do not work for JS skills.
- Turn on *Agent Skills* in the chat screen.

## Example

`examples/input/` holds a `SKILL.md` skill with a shell script and a reference, a Python script, a JavaScript script and a yaml workflow. `examples/output-text/` is their merge into one `SKILL.md`; `examples/output/` is the runnable version (`SKILL.md`, `scripts/index.html`, `.nojekyll`).

## License

GPL-3.0: free software, copyleft.

<p align="center"><b>√T|o</b> · ∇TLO</p>
