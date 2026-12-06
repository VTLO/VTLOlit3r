"""Utilitaires texte : frontmatter, nettoyage Markdown, slug. Stdlib uniquement."""
from __future__ import annotations

import re
import unicodedata

FENCE = re.compile(r"^\s*(```|~~~)")


def slugify(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:64].strip("-") or "skill"


def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def parse_frontmatter(text: str):
    """Retourne (dict, corps). YAML minimal : clés simples, blocs > et |, un niveau d'imbrication."""
    text = text.lstrip("﻿")
    m = re.match(r"^---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", text, re.S)
    if not m:
        return {}, text
    fm: dict = {}
    lines = m.group(1).split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        km = re.match(r"^([A-Za-z0-9_.-]+)\s*:\s*(.*)$", line)
        if not km or line.startswith((" ", "\t")):
            i += 1
            continue
        key, val = km.group(1), km.group(2).strip()
        i += 1
        if re.match(r"^[>|][+-]?$", val):
            block = []
            while i < len(lines) and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            sep = " " if val.startswith(">") else "\n"
            fm[key] = sep.join(block).strip()
        elif val == "":
            sub: dict = {}
            items = []
            while i < len(lines) and (lines[i].startswith((" ", "\t", "-")) or not lines[i].strip()):
                s = lines[i].strip()
                i += 1
                if not s:
                    continue
                if s.startswith("- "):
                    items.append(_unquote(s[2:]))
                else:
                    sm = re.match(r"^([A-Za-z0-9_.-]+)\s*:\s*(.*)$", s)
                    if sm:
                        sub[sm.group(1)] = _unquote(sm.group(2))
            fm[key] = items if items and not sub else sub
        else:
            fm[key] = _unquote(val)
    return fm, text[m.end():]


def strip_comments_html(md: str) -> str:
    return re.sub(r"<!--.*?-->", "", md, flags=re.S)


def clean_md(md: str) -> str:
    md = md.replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ")
    md = strip_comments_html(md)
    out, blank, in_code = [], 0, False
    for line in md.split("\n"):
        if FENCE.match(line):
            in_code = not in_code
        line = line.rstrip()
        if not line and not in_code:
            blank += 1
            if blank > 1:
                continue
        else:
            blank = 0
        out.append(line)
    return "\n".join(out).strip("\n")


def demote(md: str, levels: int) -> str:
    """Décale les titres Markdown (hors blocs de code)."""
    out, in_code = [], False
    for line in md.split("\n"):
        if FENCE.match(line):
            in_code = not in_code
        elif not in_code:
            hm = re.match(r"^(#{1,6})\s+(.*)$", line)
            if hm:
                line = "#" * min(6, len(hm.group(1)) + levels) + " " + hm.group(2)
        out.append(line)
    return "\n".join(out)


def first_para(text: str, limit: int = 400) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    para = re.split(r"\n\s*\n", text)[0]
    para = " ".join(para.split())
    return para[:limit].rstrip()


def short(s: str, n: int) -> str:
    s = " ".join((s or "").split())
    if len(s) <= n:
        return s
    cut = s[: n - 1]
    sp = cut.rfind(" ")
    if sp > n * 0.6:
        cut = cut[:sp]
    return cut.rstrip(" ,;:.") + "…"


def limit_lines(text: str, n: int):
    lines = text.rstrip("\n").split("\n")
    if len(lines) <= n:
        return "\n".join(lines), 0
    return "\n".join(lines[:n]), len(lines) - n
