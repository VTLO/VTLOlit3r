"""Command line: `vtlolit3r` (web UI by default), scan, convert, lint, integrate, guide."""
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

BANNER = "√T|o  VTLOlit3r  —  one skill, a single SKILL.md, ready for AI Edge Gallery"

AGENT_SKILL = """---
name: vtlolit3r
description: Rewrites skills (SKILL.md, sh/py scripts, yaml…) into a single SKILL.md compliant with Google AI Edge Gallery. Use when the user wants to convert or merge skills for Gallery or runs /vtlolit3r.
---

# VTLOlit3r

1. Run `vtlolit3r` in the terminal: the web interface opens locally.
2. If the user already gives paths, run `vtlolit3r convert PATH... -n NAME -o FOLDER` instead.
3. Report the path of the produced SKILL.md and how to import it into AI Edge Gallery.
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
    serve(port=a.port, open_browser=not a.no_browser, window=a.window, preload=a.paths)
    return 0


def cmd_guide(a) -> int:
    print(TERMINAL)
    return 0


def cmd_scan(a) -> int:
    found = scan_global()
    if not found:
        print("No skill found in the usual locations.")
        return 1
    for p in found:
        print(p)
    return 0


def cmd_convert(a) -> int:
    units = _units_from(a.paths)
    if a.only:
        wanted = {slugify(x) for x in a.only.split(",")}
        units = [u for u in units if u.name in wanted]
    if not units:
        print("No skill to convert.", file=sys.stderr)
        return 1
    name = a.name or (units[0].name if len(units) == 1 else "")
    if not name:
        print("Several skills: give the name of the single skill with -n NAME.", file=sys.stderr)
        return 2
    r = convert(units, name=name, description=a.description or "", lang=a.lang, budget=a.budget,
                code=a.code, homepage="" if a.no_homepage else (a.homepage or HOMEPAGE),
                runtime=a.runtime, intents=("email",) if a.email_intent else ())
    out = os.path.abspath(os.path.expanduser(a.out))
    folder = os.path.join(out, r["name"])
    for rel, text in r["files"].items():
        dest = os.path.join(folder, *rel.split("/"))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    if a.runtime == "run-js":  # GitHub Pages needs this empty file at the hosting root
        open(os.path.join(out, ".nojekyll"), "a").close()
    print(f"✔ {os.path.join(folder, 'SKILL.md')}  ({r['stats']['chars']} characters, {r['stats']['caps']} capabilities)")
    for rel in r["files"]:
        if rel != "SKILL.md":
            print(f"✔ {os.path.join(folder, *rel.split('/'))}")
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


def cmd_integrate(a) -> int:
    home = os.path.expanduser("~")
    done = 0
    for d in (".agy", ".antigravity", ".gemini", ".codex"):
        base = os.path.join(home, d)
        if os.path.isdir(base):
            target = os.path.join(base, "skills", "vtlolit3r")
            os.makedirs(target, exist_ok=True)
            with open(os.path.join(target, "SKILL.md"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(AGENT_SKILL)
            print("✔ " + target)
            done += 1
    if not done:
        print("No agent tool detected (agy, gemini, codex).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vtlolit3r", description=BANNER)
    p.add_argument("--version", action="version", version=f"VTLOlit3r {__version__}")
    sub = p.add_subparsers(dest="cmd")

    w = sub.add_parser("web", help="start the web interface (default)")
    w.add_argument("paths", nargs="*", help="files/folders to preload")
    w.add_argument("--port", type=int, default=0)
    w.add_argument("--no-browser", action="store_true", help="do not open the browser")
    w.add_argument("--window", action="store_true", help="native window (requires pywebview)")
    w.set_defaults(fn=cmd_web)

    g = sub.add_parser("guide", help="show the user guide")
    g.set_defaults(fn=cmd_guide)

    s = sub.add_parser("scan", help="list skills found on this machine")
    s.set_defaults(fn=cmd_scan)

    c = sub.add_parser("convert", help="convert from the terminal into a single SKILL.md")
    c.add_argument("paths", nargs="+", help="files, folders or .zip")
    c.add_argument("-n", "--name", help="name of the final skill (kebab-case)")
    c.add_argument("-o", "--out", default="./output", help="output folder (default: ./output)")
    c.add_argument("--only", help="skill names to keep, comma-separated")
    c.add_argument("--description", help="force the description")
    c.add_argument("--lang", choices=["en", "fr"], default="en")
    c.add_argument("--budget", type=int, default=8000, help="target size in characters (0 = unlimited)")
    c.add_argument("--code", choices=["auto", "full", "short", "none"], default="auto", help="code appendices")
    c.add_argument("--runtime", choices=["text", "run-js"], default="text",
                   help="text: single SKILL.md; run-js: SKILL.md + scripts/index.html so python/js scripts run on the device")
    c.add_argument("--email-intent", action="store_true", help="document the run_intent send_email action")
    c.add_argument("--homepage", help="URL shown in the skill manager")
    c.add_argument("--no-homepage", action="store_true")
    c.set_defaults(fn=cmd_convert)

    l = sub.add_parser("lint", help="check a SKILL.md for compliance")
    l.add_argument("fichiers", nargs="+")
    l.add_argument("--budget", type=int, default=8000)
    l.set_defaults(fn=cmd_lint)

    i = sub.add_parser("integrate", help="add /vtlolit3r to detected AI tools")
    i.set_defaults(fn=cmd_integrate)
    return p


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    p = build_parser()
    if not argv or argv[0] not in {"web", "guide", "scan", "convert", "lint", "integrate", "-h", "--help", "--version"}:
        argv = ["web"] + argv
    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
