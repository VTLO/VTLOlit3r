"""Compliance check of a SKILL.md for AI Edge Gallery (text skill, single file)."""
from __future__ import annotations

import re

from .textutil import parse_frontmatter

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def lint(text: str, folder: str = "", budget: int = 8000) -> list:
    """Returns a list of {level: ok|warn|error, msg}."""
    res = []

    def add(level, msg):
        res.append({"level": level, "msg": msg})

    if text.startswith("﻿"):
        add("error", "UTF-8 BOM at the start of the file")
    if "\r" in text:
        add("error", "CRLF line endings: use LF")
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text):
        add("error", "Control characters present")
    if not text.startswith("---\n"):
        add("error", "The file must start with a `---` frontmatter block")
        return res
    fm, body = parse_frontmatter(text)
    if not fm:
        add("error", "Frontmatter missing or not closed")
        return res
    name = str(fm.get("name", ""))
    if not name:
        add("error", "Missing `name` field")
    elif not NAME_RE.match(name) or len(name) > 64:
        add("error", f"`name` must be kebab-case (a-z, 0-9, hyphens), 64 chars max: '{name}'")
    else:
        add("ok", f"name '{name}' is valid (kebab-case)")
    if folder and name and folder != name:
        add("error", f"Folder '{folder}' must have the same name as `name` ('{name}')")
    desc = str(fm.get("description", ""))
    if not desc.strip():
        add("error", "Missing `description` field (the model uses it to pick the skill)")
    else:
        if len(desc) > 1024:
            add("error", f"`description` too long ({len(desc)} > 1024)")
        elif len(desc) < 30:
            add("warn", "`description` very short: the model may not activate the skill")
        else:
            add("ok", f"description present ({len(desc)} characters)")
    if not body.strip():
        add("error", "SKILL.md body is empty")
    elif not re.search(r"^#\s+\S", body, re.M):
        add("warn", "No level-1 heading in the body")
    fences = re.findall(r"^\s*(`{3,}|~{3,})", body, re.M)
    if len(fences) % 2:
        add("error", "Unclosed code block (odd number of fences)")
    n = len(text)
    if budget and n > budget:
        add("warn", f"Large file ({n} characters, budget {budget}): may overflow a small model's context")
    elif n > 60000:
        add("error", f"File too large ({n} characters)")
    else:
        add("ok", f"size {n} characters, {text.count(chr(10)) + 1} lines")
    if re.search(r"\b(run_js|run_intent)\b", body):
        add("warn", "Mentions `run_js` / `run_intent`: these tools need scripts/index.html or a native intent, absent from a lone SKILL.md")
    ext = re.findall(r"(?<![\w./-])(?:\./)?(?:scripts|references|assets)/[\w./-]+", re.sub(r"```.*?```", "", body, flags=re.S))
    embedded = re.findall(r"(?:Appendix|Annexe) `([^`]+)`", body)
    ext = [e for e in ext if not any(a.endswith(e.lstrip("./")) for a in embedded)]
    if ext:
        add("warn", "References to external files that are not embedded: " + ", ".join(sorted(set(ext))[:5]))
    if "metadata" in fm and isinstance(fm["metadata"], dict) and fm["metadata"].get("require-secret") == "true":
        add("warn", "`require-secret` only has an effect on a JS skill")
    if not any(r["level"] == "error" for r in res):
        add("ok", "AI Edge Gallery text-skill format: compliant")
    return res
