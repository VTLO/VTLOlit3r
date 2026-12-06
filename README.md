<p align="center"><img src="docs/banner.svg" alt="VTLOlit3r" width="100%"></p>

# VTLOlit3r

**Une skill, un seul `SKILL.md`, prête pour Google AI Edge Gallery.**

VTLOlit3r réécrit n'importe quelle skill (`SKILL.md`, scripts `.sh` / `.py` / `.ps1` / `.js`, workflows `.yaml`, `.json`…) en **un seul fichier `SKILL.md`** conforme au format des *Agent Skills* de Google AI Edge Gallery. Plusieurs skills peuvent être fusionnées en une seule.

Même principe que [VTLO_REcod3r](https://github.com/VTLO/VTLO_REcod3r) : Python sans dépendance, interface web locale, sélection libre de fichiers et de dossiers, aucune IA nécessaire pour convertir.

## Installation

Linux / macOS / Android (Termux) :

```sh
curl -fsSL https://raw.githubusercontent.com/VTLO/VTLOlit3r/main/install.sh | sh
```

Windows (PowerShell) :

```powershell
irm https://raw.githubusercontent.com/VTLO/VTLOlit3r/main/install.ps1 | iex
```

Depuis les sources : `git clone https://github.com/VTLO/VTLOlit3r && cd VTLOlit3r && python3 -m vtlolit3r`
(ou `pipx install git+https://github.com/VTLO/VTLOlit3r`). Python 3.8+ et git suffisent.

## Lancement

```sh
vtlolit3r
```

L'interface s'ouvre dans le navigateur (`127.0.0.1`, jeton aléatoire) et **le mode d'emploi s'affiche à chaque lancement**, dans l'interface et dans le terminal. Le « ? » du device le rouvre à tout moment.

1. **Sources** : scan global (à la demande), fichiers, dossier, `.zip`, chemin sur la machine avec navigateur intégré, ou texte collé.
2. **Skill Rack** : un bouton jaune = skill incluse ; **S** ouvre ses fichiers pour en décocher.
3. **Réglages** : nom du dossier final, taille cible (potentiomètre), langue, annexes de code.
4. **SKILL.md** : aperçu éditable, contrôle de conformité en direct, copie / téléchargement / enregistrement.

## Terminal

```sh
vtlolit3r scan                                   # skills trouvées sur la machine
vtlolit3r convert examples/entree -n ma-skill    # fusion en un SKILL.md dans ./sortie/ma-skill/
vtlolit3r convert ./skill --budget 4000 --code short --lang en
vtlolit3r lint sortie/ma-skill/SKILL.md          # contrôle de conformité
vtlolit3r integrer                               # ajoute /vtlolit3r à agy, Claude, Gemini, Codex
```

Options de `convert` : `-n` nom, `-o` sortie, `--only a,b` choix des skills, `--description`, `--budget` (caractères, 0 = illimité), `--code auto|full|short|none`, `--lang fr|en`, `--homepage` / `--no-homepage`.

## Ce que produit l'outil

Un dossier `<nom>/SKILL.md` :

- frontmatter `name` (kebab-case, identique au dossier) et `description` sur une ligne (≤ 1024 car.), `metadata.homepage` optionnel ;
- un rôle adapté à un modèle embarqué sans terminal, un index des capacités, puis une section par skill : quand l'utiliser, entrées à demander, procédure, étapes clés tirées des scripts, annexes de code ;
- scripts, yaml et références **embarqués dans le fichier** (pas de `scripts/` externe), condensés pour tenir dans la taille cible.

Le contrôle de conformité vérifie : frontmatter, nom, description, clôtures de code, taille, fins de ligne, références à des fichiers non embarqués, mentions `run_js` / `run_intent`.

## Importer dans AI Edge Gallery

- **Fichier** : copier le dossier sur le téléphone (`adb push`), puis *Skills → Gérer → Importer une skill locale*.
- **URL** : héberger le dossier sur GitHub Pages (avec un fichier `.nojekyll`) ou Cloudflare Pages et coller l'adresse du `SKILL.md`.
- Activer *Agent Skills* dans l'écran de chat.

## Exemple

`examples/entree/` contient une skill `SKILL.md` avec script et référence, un script Python et un workflow yaml ; `examples/sortie/vtlo-demo-lit3r/SKILL.md` est le résultat de leur fusion.

## Licence

GPL-3.0 : logiciel libre, copyleft.

<p align="center"><b>√T|o</b> · ∇TLO</p>
