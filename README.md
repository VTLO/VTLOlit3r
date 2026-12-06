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
vtlolit3r lint output/my-skill/SKILL.md          # compliance check
vtlolit3r guide                                  # print the user guide
vtlolit3r integrate                              # add /vtlolit3r to agy, Claude, Gemini, Codex
```

`convert` options: `-n` name, `-o` output, `--only a,b` pick skills, `--description`, `--budget` (characters, 0 = unlimited), `--code auto|full|short|none`, `--lang en|fr`, `--homepage` / `--no-homepage`. `web` options: `--port`, `--no-browser`, `--window` (needs `pywebview`).

## What the tool produces

A `<name>/SKILL.md` folder:

- frontmatter with `name` (kebab-case, identical to the folder) and a one-line `description` (≤ 1024 chars), optional `metadata.homepage`;
- a role suited to an on-device model with no terminal, an index of capabilities, then one section per skill: when to use it, inputs to ask for, procedure, key steps extracted from the scripts, code appendices;
- scripts, yaml and references **embedded in the file** (no external `scripts/` folder), condensed to fit the target size.

The compliance check covers: frontmatter, name, description, code fences, size, line endings, references to files that are not embedded, and `run_js` / `run_intent` mentions.

## Import into AI Edge Gallery

- **File**: copy the folder to the phone (`adb push`), then *Skills → Manage → Import local skill*.
- **URL**: host the folder on GitHub Pages (with an empty `.nojekyll` file) or Cloudflare Pages and paste the `SKILL.md` address.
- Turn on *Agent Skills* in the chat screen.

## Example

`examples/input/` holds a `SKILL.md` skill with a script and a reference, a Python script and a yaml workflow; `examples/output/vtlo-demo-lit3r/SKILL.md` is the result of merging them.

## License

GPL-3.0: free software, copyleft.

<p align="center"><b>√T|o</b> · ∇TLO</p>
