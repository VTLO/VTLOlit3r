"""Deterministic extraction (no AI): turns the files of a skill into one "capability"."""
from __future__ import annotations

import ast
import json
import re
import sys
from dataclasses import dataclass, field

from .textutil import clean_md, first_para, parse_frontmatter, short

ENV_IGNORE = {
    "HOME", "PATH", "PWD", "USER", "IFS", "SHELL", "TMPDIR", "LANG", "TERM", "OLDPWD", "UID",
    "EUID", "HOSTNAME", "RANDOM", "LINENO", "BASH", "BASH_SOURCE", "PIPESTATUS", "OSTYPE", "PS1",
    "TRUE", "FALSE", "NULL", "EOF", "DEBUG", "INFO", "WARN", "ERROR", "TODO", "FIXME", "NOTE",
}
LANG_OF = {
    ".sh": "bash", ".bash": "bash", ".zsh": "bash", ".py": "python", ".js": "javascript",
    ".mjs": "javascript", ".cjs": "javascript", ".ts": "typescript", ".ps1": "powershell",
    ".bat": "bat", ".cmd": "bat", ".yaml": "yaml", ".yml": "yaml", ".json": "json",
    ".toml": "toml", ".rb": "ruby", ".pl": "perl", ".lua": "lua", ".html": "html",
    ".xml": "xml", ".ini": "ini", ".cfg": "ini",
}


@dataclass
class Cap:
    name: str
    title: str
    description: str = ""
    origin: str = ""
    body: str = ""
    inputs: list = field(default_factory=list)
    env: list = field(default_factory=list)
    steps: list = field(default_factory=list)
    deps: list = field(default_factory=list)
    blocks: list = field(default_factory=list)   # (rel, lang, text)
    refs: list = field(default_factory=list)     # (rel, text markdown)
    scripts: list = field(default_factory=list)  # dicts: rel, ext, lang, desc, inputs, env, code


def _uniq(seq):
    seen, out = set(), []
    for x in seq:
        if x and x not in seen:
            seen.add(x)
            out.append(x)
    return out


def _noise(c: str) -> bool:
    c = c.strip()
    return (not c) or re.fullmatch(r"[-=#*_~/\\\s.+]+", c) is not None or c.lower().startswith(
        ("shellcheck", "shfmt", "eslint", "pylint", "noqa", "type:", "-*-", "vim:", "coding"))


# ---------- scripts ----------

def _lead_comment(text: str, marker: str = "#") -> str:
    out = []
    for i, line in enumerate(text.split("\n")):
        s = line.strip()
        if i == 0 and s.startswith("#!"):
            continue
        if s.startswith(marker) and not s.startswith(marker + "!"):
            out.append(s.lstrip(marker).strip())
        elif not s and not out:
            continue
        else:
            break
    out = [c for c in out if not _noise(c)]
    return " ".join(out)


def _comment_steps(text: str, markers=("#", "//"), limit: int = 25):
    steps, buf = [], []
    skip = {"fi", "done", "esac", "}", "{", "then", "do", "else", "endif", "end", ");", ")"}
    for i, line in enumerate(text.split("\n")):
        s = line.strip()
        if i == 0 and s.startswith("#!"):
            continue
        m = next((mk for mk in markers if s.startswith(mk)), None)
        if m:
            c = s[len(m):].strip(" #/*-=")
            if not _noise(c) and not c.lower().startswith(("usage", "shellcheck")):
                buf.append(c)
            continue
        if not s or s in skip:
            continue
        if buf:
            steps.append(short(" ".join(buf), 140) + " → `" + short(s, 90) + "`")
            buf = []
        if len(steps) >= limit:
            break
    return steps


def summarize_py(text: str) -> dict:
    out = dict(desc="", inputs=[], env=[], steps=[], deps=[])
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return summarize_generic(text)
    out["desc"] = first_para(ast.get_docstring(tree) or "")
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Attribute) and f.attr == "add_argument":
                names = [a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                kw = {k.arg: k.value for k in node.keywords if isinstance(k.value, ast.Constant)}
                hlp = kw["help"].value if "help" in kw else ""
                dflt = f" (default: {kw['default'].value})" if "default" in kw else ""
                if names:
                    out["inputs"].append("`" + " ".join(names) + "`" + (f" — {hlp}" if hlp else "") + dflt)
            elif (isinstance(f, ast.Attribute) and f.attr in ("getenv", "get") and node.args
                  and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                tgt = ast.dump(f.value)
                if "environ" in tgt or "os" in tgt:
                    out["env"].append(node.args[0].value)
        elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr == "environ":
            sl = node.slice
            sl = getattr(sl, "value", sl) if not isinstance(sl, ast.Constant) else sl
            val = sl.value if isinstance(sl, ast.Constant) else sl
            if isinstance(val, str):
                out["env"].append(val)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = first_para(ast.get_docstring(node) or "", 140)
            args = ", ".join(a.arg for a in node.args.args if a.arg not in ("self", "cls"))
            if doc or node.name == "main":
                out["steps"].append(f"`{node.name}({args})`" + (f" — {doc}" if doc else ""))
    std = getattr(sys, "stdlib_module_names", None)
    if std:
        mods = []
        for node in tree.body:
            if isinstance(node, ast.Import):
                mods += [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                mods.append(node.module.split(".")[0])
        out["deps"] = _uniq(m for m in mods if m not in std and m != "__future__")
    if not out["steps"]:
        out["steps"] = _comment_steps(text)
    out["env"] = _uniq(out["env"])
    return out


def summarize_sh(text: str) -> dict:
    out = dict(desc=_lead_comment(text), inputs=[], env=[], steps=[], deps=[])
    um = re.search(r"^\s*#\s*(?:usage|utilisation)\s*:?\s*(.+)$", text, re.I | re.M)
    if um:
        out["inputs"].append("Usage: `" + um.group(1).strip() + "`")
    pos = {}
    for m in re.finditer(r"\$\{?([1-9])(?::?-([^}\s]*))?\}?", text):
        pos.setdefault(m.group(1), m.group(2))
    if not um:
        for n, d in sorted(pos.items()):
            out["inputs"].append(f"argument {n}" + (f" (default: {d})" if d else ""))
    for m in re.finditer(r"^\s*(-{1,2}[A-Za-z0-9][\w-]*(?:\|-{1,2}[\w-]+)*)\)", text, re.M):
        out["inputs"].append("option `" + m.group(1) + "`")
    for m in re.finditer(r"getopts\s+[\"']([^\"']+)[\"']", text):
        out["inputs"].append("options `" + m.group(1) + "`")
    assigned = set(re.findall(r"^\s*(?:export\s+|local\s+|readonly\s+)?([A-Za-z_][A-Za-z0-9_]*)=", text, re.M))
    used = re.findall(r"\$\{?([A-Z][A-Z0-9_]{2,})", text)
    env = [v for v in used if v not in ENV_IGNORE and v not in assigned]
    env += [m.group(1) for m in re.finditer(r"\$\{([A-Z][A-Z0-9_]{2,}):[-=?]", text) if m.group(1) not in ENV_IGNORE]
    out["env"] = _uniq(env)
    fn = re.findall(r"^\s*(?:function\s+)?([A-Za-z_][\w-]*)\s*\(\)\s*\{?", text, re.M)
    out["steps"] = _comment_steps(text, ("#",))
    if not out["steps"] and fn:
        out["steps"] = [f"function `{f}()`" for f in _uniq(fn)[:15]]
    out["inputs"] = _uniq(out["inputs"])
    return out


def summarize_ps1(text: str) -> dict:
    out = dict(desc="", inputs=[], env=[], steps=[], deps=[])
    m = re.search(r"<#(.*?)#>", text, re.S)
    if m:
        block = m.group(1)
        sm = re.search(r"\.(?:SYNOPSIS|DESCRIPTION)\s*(.+?)(?:\n\s*\.|\Z)", block, re.S)
        out["desc"] = first_para(sm.group(1) if sm else block)
    else:
        out["desc"] = _lead_comment(text)
    pm = re.search(r"param\s*\((.*?)\)", text, re.S | re.I)
    if pm:
        out["inputs"] = ["parameter `$" + v + "`" for v in _uniq(re.findall(r"\$(\w+)", pm.group(1)))]
    out["env"] = _uniq(re.findall(r"\$env:([A-Za-z_]\w+)", text, re.I))
    out["steps"] = _comment_steps(text, ("#",))
    return out


def summarize_generic(text: str) -> dict:
    out = dict(desc="", inputs=[], env=[], steps=[], deps=[])
    m = re.match(r"\s*/\*\*?(.*?)\*/", text, re.S)
    if m:
        out["desc"] = first_para(re.sub(r"^\s*\*\s?", "", m.group(1), flags=re.M).strip())
    else:
        out["desc"] = _lead_comment(text, "//") or _lead_comment(text, "#")
    out["env"] = _uniq(re.findall(r"process\.env\.([A-Z][A-Z0-9_]+)", text) + re.findall(r"environ(?:\.get)?\(?\[?[\"']([A-Z][A-Z0-9_]+)", text))
    fns = re.findall(r"^\s*(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)", text, re.M)
    out["steps"] = _comment_steps(text) or [f"`{n}({a.strip()})`" for n, a in fns[:15]]
    return out


def summarize_yaml(text: str) -> dict:
    out = dict(desc="", inputs=[], env=[], steps=[], deps=[])
    nm = re.search(r"^(?:name|title)\s*:\s*(.+)$", text, re.M)
    dm = re.search(r"^description\s*:\s*(.+)$", text, re.M)
    out["desc"] = _unq(dm.group(1)) if dm else (_lead_comment(text) or (_unq(nm.group(1)) if nm else ""))
    cur = None
    for line in text.split("\n"):
        m = re.match(r"^\s*-?\s*(name|title|step|task|id)\s*:\s*(.+)$", line)
        if m and line.startswith((" ", "-")):
            cur = _unq(m.group(2))
            out["steps"].append(cur)
            continue
        m = re.match(r"^\s*(run|prompt|command|cmd|script|action|uses)\s*:\s*(.+)$", line)
        if m and out["steps"] and not m.group(2).strip() in ("|", ">", "|-", ">-"):
            out["steps"][-1] += " → `" + short(_unq(m.group(2)), 90) + "`"
    out["env"] = _uniq(re.findall(r"\$\{\{?\s*(?:secrets\.|env\.)?([A-Z][A-Z0-9_]{2,})", text))
    out["steps"] = _uniq(out["steps"])[:25]
    return out


def _unq(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def summarize_json(text: str) -> dict:
    out = dict(desc="", inputs=[], env=[], steps=[], deps=[])
    try:
        data = json.loads(text)
    except ValueError:
        return out
    if isinstance(data, dict):
        out["desc"] = short(str(data.get("description") or data.get("name") or ""), 300)
        sc = data.get("scripts")
        if isinstance(sc, dict):
            out["steps"] = [f"`{k}` → `{short(str(v), 80)}`" for k, v in list(sc.items())[:20]]
        for key in ("steps", "tasks", "workflow", "pipeline"):
            v = data.get(key)
            if isinstance(v, list):
                out["steps"] += [short(str(s.get("name") or s.get("title") or s) if isinstance(s, dict) else str(s), 120) for s in v[:25]]
        if not out["steps"]:
            out["steps"] = ["keys: " + ", ".join(f"`{k}`" for k in list(data)[:15])]
    return out


def summarize(rel: str, text: str, ext: str) -> dict:
    if ext == ".py":
        return summarize_py(text)
    if ext in (".sh", ".bash", ".zsh", ".bat", ".cmd"):
        return summarize_sh(text)
    if ext == ".ps1":
        return summarize_ps1(text)
    if ext in (".yaml", ".yml", ".toml", ".ini", ".cfg"):
        return summarize_yaml(text)
    if ext == ".json":
        return summarize_json(text)
    if ext == "":
        first = text.split("\n", 1)[0]
        return summarize_py(text) if "python" in first else summarize_sh(text)
    return summarize_generic(text)


# ---------- unit → capability ----------

def md_title(md: str, fallback: str) -> str:
    m = re.search(r"^#\s+(.+)$", md, re.M)
    return m.group(1).strip() if m else fallback


def build_cap(unit, exclude=None) -> Cap:
    exclude = set(exclude or [])
    files = [f for f in unit.files if f.rel not in exclude]
    cap = Cap(name=unit.name, title=" ".join(w[:1].upper() + w[1:] for w in unit.name.replace("-", " ").split()), origin=unit.origin)
    skill = next((f for f in files if f.base.lower() == "skill.md"), None)
    descs = []
    if skill:
        fm, body = parse_frontmatter(skill.text)
        cap.description = short(str(fm.get("description", "")), 600)
        cap.body = clean_md(body)
        t = md_title(cap.body, "")
        cap.title = t or str(fm.get("name") or cap.title)
        if t:
            cap.body = re.sub(r"^#\s+.+\n?", "", cap.body, count=1).lstrip("\n")
        if not cap.description:
            cap.description = short(first_para(re.sub(r"^#.*$", "", cap.body, flags=re.M)), 300)
    for f in files:
        if f is skill:
            continue
        ext, kind = f.ext, f.kind
        if kind == "doc":
            md = clean_md(f.text)
            if not cap.description and not skill and f.base.lower().startswith("readme"):
                cap.description = short(first_para(re.sub(r"^#.*$", "", md, flags=re.M)), 300)
                cap.title = md_title(md, cap.title)
            cap.refs.append((f.rel, md))
            continue
        s = summarize(f.rel, f.text, ext)
        if s["desc"]:
            descs.append(s["desc"])
        cap.inputs += s["inputs"]
        cap.env += s["env"]
        cap.deps += s["deps"]
        for st in s["steps"]:
            cap.steps.append(st if len(files) - (1 if skill else 0) == 1 else f"[{f.base}] {st}")
        cap.blocks.append((f.rel, LANG_OF.get(ext, ""), f.text.rstrip("\n")))
        cap.scripts.append({"rel": f.rel, "ext": ext, "lang": LANG_OF.get(ext, ""), "desc": s["desc"],
                            "inputs": s["inputs"], "env": s["env"], "code": f.text.rstrip("\n")})
    if not cap.description and descs:
        cap.description = short(descs[0], 300)
    if not cap.description:
        cap.description = f"Procedure \"{cap.title}\"."
    cap.inputs, cap.env, cap.deps = _uniq(cap.inputs), _uniq(cap.env), _uniq(cap.deps)
    cap.steps = _uniq(cap.steps)[:30]
    return cap
