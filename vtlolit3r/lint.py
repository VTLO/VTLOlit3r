"""Contrôle de conformité d'un SKILL.md pour AI Edge Gallery (skill texte, un seul fichier)."""
from __future__ import annotations

import re

from .textutil import parse_frontmatter

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def lint(text: str, folder: str = "", budget: int = 8000) -> list:
    """Retourne une liste de {level: ok|warn|error, msg}."""
    res = []

    def add(level, msg):
        res.append({"level": level, "msg": msg})

    if text.startswith("﻿"):
        add("error", "BOM UTF-8 présent en tête de fichier")
    if "\r" in text:
        add("error", "Fins de ligne CRLF : utiliser LF")
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text):
        add("error", "Caractères de contrôle présents")
    if not text.startswith("---\n"):
        add("error", "Le fichier doit commencer par un bloc frontmatter `---`")
        return res
    fm, body = parse_frontmatter(text)
    if not fm:
        add("error", "Frontmatter introuvable ou non fermé")
        return res
    name = str(fm.get("name", ""))
    if not name:
        add("error", "Champ `name` manquant")
    elif not NAME_RE.match(name) or len(name) > 64:
        add("error", f"`name` doit être en kebab-case (a-z, 0-9, tirets), 64 car. max : « {name} »")
    else:
        add("ok", f"name « {name} » valide (kebab-case)")
    if folder and name and folder != name:
        add("error", f"Le dossier « {folder} » doit porter le même nom que `name` (« {name} »)")
    desc = str(fm.get("description", ""))
    if not desc.strip():
        add("error", "Champ `description` manquant (le modèle s'en sert pour choisir la skill)")
    else:
        if len(desc) > 1024:
            add("error", f"`description` trop longue ({len(desc)} > 1024)")
        elif len(desc) < 30:
            add("warn", "`description` très courte : le modèle risque de ne pas activer la skill")
        else:
            add("ok", f"description présente ({len(desc)} caractères)")
    if not body.strip():
        add("error", "Corps du SKILL.md vide")
    elif not re.search(r"^#\s+\S", body, re.M):
        add("warn", "Aucun titre de niveau 1 dans le corps")
    fences = re.findall(r"^\s*(`{3,}|~{3,})", body, re.M)
    if len(fences) % 2:
        add("error", "Bloc de code non fermé (nombre de clôtures impair)")
    n = len(text)
    if budget and n > budget:
        add("warn", f"Fichier volumineux ({n} caractères, budget {budget}) : risque de saturer le contexte d'un petit modèle")
    elif n > 60000:
        add("error", f"Fichier trop volumineux ({n} caractères)")
    else:
        add("ok", f"taille {n} caractères, {text.count(chr(10)) + 1} lignes")
    if re.search(r"\b(run_js|run_intent)\b", body):
        add("warn", "Mention de `run_js` / `run_intent` : ces outils exigent scripts/index.html ou une intention native, absents d'un SKILL.md seul")
    ext = re.findall(r"(?<![\w./-])(?:\./)?(?:scripts|references|assets)/[\w./-]+", re.sub(r"```.*?```", "", body, flags=re.S))
    if ext:
        add("warn", "Références à des fichiers externes non embarqués : " + ", ".join(sorted(set(ext))[:5]))
    if "metadata" in fm and isinstance(fm["metadata"], dict) and fm["metadata"].get("require-secret") == "true":
        add("warn", "`require-secret` n'a d'effet que pour une skill JS")
    if not any(r["level"] == "error" for r in res):
        add("ok", "Format skill texte AI Edge Gallery : conforme")
    return res
