"""Ligne de commande : `vtlolit3r` (interface web par défaut), scan, convert, lint, integrer."""
from __future__ import annotations

import argparse
import os
import sys

from . import __version__
from .engine import convert
from .guide import TERMINAL
from .lint import lint
from .render import HOMEPAGE
from .sources import group_units, read_path, scan_global
from .textutil import slugify

BANNER = "√T|o  VTLOlit3r  —  une skill, un seul SKILL.md, prête pour AI Edge Gallery"

AGENT_SKILL = """---
name: vtlolit3r
description: Réécrit des skills (SKILL.md, scripts sh/py, yaml…) en un seul SKILL.md conforme à Google AI Edge Gallery. Utiliser quand l'utilisateur veut convertir ou fusionner des skills pour Gallery ou lance /vtlolit3r.
---

# VTLOlit3r

1. Lance la commande `vtlolit3r` dans le terminal : l'interface web s'ouvre en local.
2. Si l'utilisateur donne déjà des chemins, lance plutôt `vtlolit3r convert CHEMIN... -n NOM -o DOSSIER`.
3. Rappelle le chemin du SKILL.md produit et la manière de l'importer dans AI Edge Gallery.
"""


def _units_from(paths: list) -> list:
    units, n = [], 0
    for p in paths:
        for u in group_units(read_path(p), os.path.basename(os.path.abspath(os.path.expanduser(p)))):
            n += 1
            u.id = f"u{n}"
            units.append(u)
    return units


def cmd_web(a) -> int:
    from .server import serve
    serve(port=a.port, open_browser=not a.no_browser, window=a.fenetre, preload=a.chemins)
    return 0


def cmd_guide(a) -> int:
    print(TERMINAL)
    return 0


def cmd_scan(a) -> int:
    found = scan_global()
    if not found:
        print("Aucune skill trouvée dans les emplacements habituels.")
        return 1
    for p in found:
        print(p)
    return 0


def cmd_convert(a) -> int:
    units = _units_from(a.chemins)
    if a.only:
        wanted = {slugify(x) for x in a.only.split(",")}
        units = [u for u in units if u.name in wanted]
    if not units:
        print("Aucune skill à convertir.", file=sys.stderr)
        return 1
    name = a.name or (units[0].name if len(units) == 1 else "")
    if not name:
        print("Plusieurs skills : indiquez le nom de la skill unique avec -n NOM.", file=sys.stderr)
        return 2
    r = convert(units, name=name, description=a.description or "", lang=a.lang, budget=a.budget,
                code=a.code, homepage="" if a.no_homepage else (a.homepage or HOMEPAGE))
    out = os.path.abspath(os.path.expanduser(a.out))
    folder = os.path.join(out, r["name"])
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, "SKILL.md")
    with open(target, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(r["text"])
    print(f"✔ {target}  ({r['stats']['chars']} caractères, {r['stats']['caps']} capacité(s))")
    for it in r["lint"]:
        sym = {"ok": "✔", "warn": "!", "error": "✘"}[it["level"]]
        print(f"  {sym} {it['msg']}")
    for n in r["notes"][:10]:
        print(f"  · {n}")
    return 1 if any(i["level"] == "error" for i in r["lint"]) else 0


def cmd_lint(a) -> int:
    rc = 0
    for p in a.fichiers:
        with open(p, encoding="utf-8") as fh:
            text = fh.read()
        folder = os.path.basename(os.path.dirname(os.path.abspath(p)))
        print(p)
        for it in lint(text, folder=folder, budget=a.budget):
            print("  " + {"ok": "✔", "warn": "!", "error": "✘"}[it["level"]], it["msg"])
            rc = 1 if it["level"] == "error" else rc
    return rc


def cmd_integrer(a) -> int:
    home = os.path.expanduser("~")
    done = 0
    for d in (".agy", ".antigravity", ".gemini", ".claude", ".codex"):
        base = os.path.join(home, d)
        if os.path.isdir(base):
            target = os.path.join(base, "skills", "vtlolit3r")
            os.makedirs(target, exist_ok=True)
            with open(os.path.join(target, "SKILL.md"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(AGENT_SKILL)
            print("✔ " + target)
            done += 1
    if not done:
        print("Aucun outil IA détecté (agy, gemini, claude, codex).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vtlolit3r", description=BANNER)
    p.add_argument("--version", action="version", version=f"VTLOlit3r {__version__}")
    sub = p.add_subparsers(dest="cmd")

    w = sub.add_parser("web", help="lancer l'interface web (par défaut)")
    w.add_argument("chemins", nargs="*", help="fichiers/dossiers à précharger")
    w.add_argument("--port", type=int, default=0)
    w.add_argument("--no-browser", action="store_true", help="ne pas ouvrir le navigateur")
    w.add_argument("--fenetre", action="store_true", help="fenêtre native (pywebview requis)")
    w.set_defaults(fn=cmd_web)

    g = sub.add_parser("guide", help="afficher le mode d'emploi")
    g.set_defaults(fn=cmd_guide)

    s = sub.add_parser("scan", help="lister les skills trouvées sur la machine")
    s.set_defaults(fn=cmd_scan)

    c = sub.add_parser("convert", help="convertir en terminal vers un SKILL.md unique")
    c.add_argument("chemins", nargs="+", help="fichiers, dossiers ou .zip")
    c.add_argument("-n", "--name", help="nom de la skill finale (kebab-case)")
    c.add_argument("-o", "--out", default="./sortie", help="dossier de sortie (défaut : ./sortie)")
    c.add_argument("--only", help="noms de skills à garder, séparés par des virgules")
    c.add_argument("--description", help="description imposée")
    c.add_argument("--lang", choices=["fr", "en"], default="fr")
    c.add_argument("--budget", type=int, default=8000, help="taille cible en caractères (0 = illimité)")
    c.add_argument("--code", choices=["auto", "full", "short", "none"], default="auto", help="annexes de code")
    c.add_argument("--homepage", help="URL affichée dans le gestionnaire de skills")
    c.add_argument("--no-homepage", action="store_true")
    c.set_defaults(fn=cmd_convert)

    l = sub.add_parser("lint", help="vérifier la conformité d'un SKILL.md")
    l.add_argument("fichiers", nargs="+")
    l.add_argument("--budget", type=int, default=8000)
    l.set_defaults(fn=cmd_lint)

    i = sub.add_parser("integrer", help="ajouter /vtlolit3r aux outils IA détectés")
    i.set_defaults(fn=cmd_integrer)
    return p


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    p = build_parser()
    if not argv or argv[0] not in {"web", "guide", "scan", "convert", "lint", "integrer", "-h", "--help", "--version"}:
        argv = ["web"] + argv
    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except (FileNotFoundError, ValueError) as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 1
