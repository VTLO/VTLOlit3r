"""Assemblage d'un SKILL.md unique conforme au format AI Edge Gallery (skill texte)."""
from __future__ import annotations

import re

from .extract import Cap
from .textutil import demote, limit_lines, short, slugify

HOMEPAGE = "https://github.com/VTLO/VTLOlit3r"

T = {
    "fr": {
        "role": "Rôle",
        "role_txt": ("Tu es un assistant embarqué, sans terminal ni accès aux fichiers. Cette skill regroupe {n} capacité(s). "
                     "Choisis celle qui correspond à la demande, suis sa procédure pas à pas et réponds de façon concise. "
                     "Quand une commande ou un script est nécessaire, donne-le à l'utilisateur dans un bloc de code au lieu de prétendre l'exécuter."),
        "caps": "Capacités",
        "when": "Quand l'utiliser",
        "inputs": "À demander à l'utilisateur",
        "env": "Variable d'environnement",
        "deps": "Prérequis côté utilisateur",
        "proc": "Procédure",
        "steps": "Étapes clés issues des scripts",
        "annex": "Annexes",
        "annex_item": "Annexe",
        "refs": "Références",
        "answer": "Réponse",
        "answer_txt": ["Réponds dans la langue de l'utilisateur.", "Annonce la capacité choisie, puis déroule la procédure.",
                       "Si une information d'entrée manque, pose une question courte avant d'agir."],
        "multi_desc": "Skill unique regroupant : {items}. À utiliser quand la demande correspond à l'une de ces capacités.",
        "cut": "{k} ligne(s) omise(s)",
    },
    "en": {
        "role": "Role",
        "role_txt": ("You are an on-device assistant with no terminal or file access. This skill bundles {n} capability(ies). "
                     "Pick the one matching the request, follow its procedure step by step and keep answers concise. "
                     "When a command or script is needed, hand it to the user in a code block instead of pretending to run it."),
        "caps": "Capabilities",
        "when": "When to use",
        "inputs": "Ask the user for",
        "env": "Environment variable",
        "deps": "User-side prerequisites",
        "proc": "Procedure",
        "steps": "Key steps from the scripts",
        "annex": "Appendices",
        "annex_item": "Appendix",
        "refs": "References",
        "answer": "Answer",
        "answer_txt": ["Reply in the user's language.", "State the chosen capability, then walk through the procedure.",
                       "If an input is missing, ask one short question before acting."],
        "multi_desc": "Single skill bundling: {items}. Use it when the request matches one of these capabilities.",
        "cut": "{k} line(s) omitted",
    },
}

# (lignes max par annexe, lignes max par référence)
LEVELS = [(150, 80), (30, 40), (12, 0), (0, 0), (0, 0)]


def nice(name: str) -> str:
    return " ".join(w[:1].upper() + w[1:] for w in name.replace("-", " ").split())


def yaml_scalar(s: str) -> str:
    s = " ".join((s or "").split())
    if (re.search(r"(^[-?:,\[\]{}#&*!|>'\"%@`])|(: )|( #)|(:$)", s) or s != s.strip()):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return s


def fence(text: str, lang: str) -> str:
    f = "```"
    while f in text:
        f += "`"
    return f"{f}{lang}\n{text}\n{f}"


def build_description(caps: list, lang: str, override: str = "") -> str:
    if override.strip():
        return short(override, 1000)
    if len(caps) == 1:
        d = caps[0].description
        return short(d, 1000) if d else short(caps[0].title, 1000)
    items = "; ".join(f"{c.title} ({short(c.description, 90)})" for c in caps)
    d = T[lang]["multi_desc"].format(items=items)
    if len(d) > 1000:
        names = ", ".join(c.title for c in caps)
        d = T[lang]["multi_desc"].format(items=names)
    return short(d, 1000)


def render_cap(cap: Cap, idx: int, multi: bool, level: int, lang: str, code: str, notes: list) -> str:
    t = T[lang]
    nb, nr = LEVELS[level]
    if code == "none":
        nb = 0
    out = []
    if multi:
        out.append(f"## {idx}. {cap.title}")
    out.append(f"**{t['when']} :** {cap.description}")
    inputs = list(cap.inputs) + [f"{t['env']} `{e}`" for e in cap.env]
    if inputs:
        out.append(f"**{t['inputs']} :**\n" + "\n".join(f"- {x}" for x in inputs[: (6 if level >= 4 else 20)]))
    if cap.deps:
        out.append(f"**{t['deps']} :** " + ", ".join(f"`{d}`" for d in cap.deps))
    if cap.body:
        body = demote(cap.body, 1 if multi else 0)
        if level >= 4 and len(body) > 1800:
            body = body[:1800].rsplit("\n", 1)[0] + "\n…"
            notes.append(f"{cap.title}: instructions tronquées")
        out.append(f"**{t['proc']} :**\n\n{body}" if not body.lstrip().startswith("#") else body)
    if cap.steps and (not cap.body or level <= 3):
        steps = cap.steps[: (10 if level >= 4 else 30)]
        label = t["steps"] if cap.body else t["proc"]
        out.append(f"**{label} :**\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)))
    if cap.blocks and nb > 0:
        parts = []
        for rel, lg, text in cap.blocks:
            shown, cut = limit_lines(text, nb)
            if cut:
                notes.append(f"{rel}: " + t["cut"].format(k=cut))
                shown += f"\n# … ({t['cut'].format(k=cut)})" if lg in ("bash", "python", "yaml", "toml", "ini", "ruby", "perl") else f"\n// … ({t['cut'].format(k=cut)})"
            parts.append(f"{t['annex_item']} `{rel}`\n{fence(shown, lg)}")
        out.append(f"**{t['annex']} :**\n\n" + "\n\n".join(parts))
    elif cap.blocks:
        notes.append(f"{cap.title}: annexes de code retirées ({len(cap.blocks)})")
    if cap.refs and nr > 0:
        parts = []
        for rel, md in cap.refs:
            shown, cut = limit_lines(demote(md, 3 if multi else 2), nr)
            if cut:
                notes.append(f"{rel}: " + t["cut"].format(k=cut))
            parts.append(f"{t['annex_item']} `{rel}`\n\n{shown}")
        out.append(f"**{t['refs']} :**\n\n" + "\n\n".join(parts))
    elif cap.refs and nr == 0 and level == 2:
        heads = []
        for rel, md in cap.refs:
            hs = [m.group(1).strip() for m in re.finditer(r"^#{1,4}\s+(.+)$", md, re.M)][:8]
            heads.append(f"`{rel}`" + (" : " + " / ".join(hs) if hs else ""))
        out.append(f"**{t['refs']} :** " + " ; ".join(heads))
    return "\n\n".join(out)


def compose(caps: list, name: str = "", description: str = "", lang: str = "fr", budget: int = 8000,
            code: str = "auto", homepage: str = HOMEPAGE) -> dict:
    lang = lang if lang in T else "fr"
    t = T[lang]
    multi = len(caps) > 1
    name = slugify(name) if name else (slugify(caps[0].name) if caps else "skill")
    desc = build_description(caps, lang, description)
    title = caps[0].title if not multi else nice(name)
    start = {"full": 0, "short": 2, "none": 3}.get(code, 0)
    text, level, notes = "", start, []
    for level in range(start, len(LEVELS)):
        notes = []
        parts = [f"# {title}"]
        if multi:
            parts.append(f"## {t['role']}\n{t['role_txt'].format(n=len(caps))}")
            parts.append(f"## {t['caps']}\n" + "\n".join(f"{i}. **{c.title}** — {short(c.description, 140)}" for i, c in enumerate(caps, 1)))
        else:
            parts.append(t["role_txt"].format(n=1).split(". ", 1)[0] + ".")
        for i, c in enumerate(caps, 1):
            parts.append(render_cap(c, i, multi, level, lang, code, notes))
        parts.append(f"## {t['answer']}\n" + "\n".join(f"- {x}" for x in t["answer_txt"]))
        body = "\n\n".join(p for p in parts if p.strip())
        fm = ["---", f"name: {name}", f"description: {yaml_scalar(desc)}"]
        if homepage:
            fm += ["metadata:", f"  homepage: {homepage}"]
        fm.append("---")
        text = "\n".join(fm) + "\n\n" + re.sub(r"\n{3,}", "\n\n", body).strip() + "\n"
        if budget <= 0 or len(text) <= budget or code == "full":
            break
    return {"text": text, "name": name, "description": desc, "level": level, "notes": notes}
