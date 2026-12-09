"""Reading sources (file, folder, zip, pasted text, scan) and grouping them into skills."""
from __future__ import annotations

import io
import os
import re
import zipfile
from dataclasses import dataclass, field

from .textutil import parse_frontmatter, slugify

TEXT_EXT = {
    ".md", ".markdown", ".txt", ".sh", ".bash", ".zsh", ".py", ".yaml", ".yml", ".json",
    ".js", ".mjs", ".cjs", ".ts", ".ps1", ".bat", ".cmd", ".toml", ".html", ".cfg", ".ini",
    ".rb", ".pl", ".lua", ".csv", ".xml",
}
NAMED_TEXT = {"makefile", "dockerfile", "skill.md"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".idea", ".vscode"}
SKIP_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "license", "license.md", "license.txt"}
MAX_FILE = 400_000
MAX_FILES = 3000
MAX_TOTAL = 40_000_000

SCAN_DIRS = [
    "~/.agy/skills", "~/.antigravity/skills", "~/.agents/skills", "~/.gemini/skills",
    "~/.gemini/antigravity/skills", "~/.codex/skills",
    "./.agent/skills", "./.agents/skills", "./.agy/skills",
]
# Extra folders to scan can be given with VTLOLIT3R_SCAN_DIRS (separated by os.pathsep).
SCAN_DIRS += [d for d in os.environ.get("VTLOLIT3R_SCAN_DIRS", "").split(os.pathsep) if d]


@dataclass
class SrcFile:
    rel: str
    text: str

    @property
    def ext(self) -> str:
        return os.path.splitext(self.rel)[1].lower()

    @property
    def base(self) -> str:
        return self.rel.rsplit("/", 1)[-1]

    @property
    def kind(self) -> str:
        b = self.base.lower()
        if b == "skill.md":
            return "skill"
        if self.ext in (".sh", ".bash", ".zsh", ".py", ".js", ".mjs", ".cjs", ".ts", ".ps1", ".bat", ".cmd", ".rb", ".pl", ".lua"):
            return "script"
        if self.ext in (".yaml", ".yml", ".json", ".toml", ".cfg", ".ini", ".xml"):
            return "config"
        if self.ext in (".md", ".markdown", ".txt", ".html", ".csv"):
            return "doc"
        return "autre"


@dataclass
class Unit:
    name: str
    origin: str
    files: list = field(default_factory=list)
    has_skill_md: bool = False
    id: str = ""

    def public(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "origin": self.origin,
            "skill_md": self.has_skill_md,
            "files": [{"rel": f.rel, "kind": f.kind, "size": len(f.text)} for f in self.files],
        }


def decode_bytes(b: bytes):
    if b"\0" in b[:4096]:
        return None
    for enc in ("utf-8-sig", "utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig",):
        try:
            return b.decode(enc).replace("\r\n", "\n").replace("\r", "\n")
        except UnicodeDecodeError:
            continue
    try:
        return b.decode("latin-1").replace("\r\n", "\n").replace("\r", "\n")
    except Exception:
        return None


def accept_name(rel: str) -> bool:
    parts = rel.replace("\\", "/").split("/")
    if any(p in SKIP_DIRS for p in parts[:-1]):
        return False
    base = parts[-1]
    if base.lower() in SKIP_FILES:
        return False
    ext = os.path.splitext(base)[1].lower()
    return ext in TEXT_EXT or base.lower() in NAMED_TEXT or ext == ""


def make_file(rel: str, data: bytes):
    rel = rel.replace("\\", "/").lstrip("/")
    if not rel or ".." in rel.split("/") or not accept_name(rel):
        return None
    if len(data) > MAX_FILE:
        return None
    text = decode_bytes(data)
    if text is None:
        return None
    if os.path.splitext(rel)[1] == "" and rel.rsplit("/", 1)[-1].lower() not in NAMED_TEXT and not text.startswith("#!"):
        return None
    return SrcFile(rel, text)


def read_zip(data: bytes, prefix: str = "") -> list:
    out, total = [], 0
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            if info.is_dir() or info.file_size > MAX_FILE:
                continue
            total += info.file_size
            if total > MAX_TOTAL or len(out) >= MAX_FILES:
                break
            f = make_file(info.filename, z.read(info))
            if f:
                if prefix:
                    f.rel = prefix + "/" + f.rel
                out.append(f)
    return out


def read_path(p: str) -> list:
    p = os.path.abspath(os.path.expanduser(p))
    if not os.path.exists(p):
        raise FileNotFoundError(p)
    if os.path.isfile(p):
        with open(p, "rb") as fh:
            data = fh.read(MAX_FILE * 25 + 1)
        if p.lower().endswith(".zip"):
            return read_zip(data, prefix=os.path.splitext(os.path.basename(p))[0])
        f = make_file(os.path.basename(p), data[: MAX_FILE + 1])
        if not f:
            raise ValueError("File not readable as text: " + p)
        return [f]
    root = os.path.basename(p.rstrip(os.sep)) or "dossier"
    out, total = [], 0
    for dp, dn, fn in os.walk(p):
        dn[:] = sorted(d for d in dn if d not in SKIP_DIRS)
        for name in sorted(fn):
            full = os.path.join(dp, name)
            if os.path.islink(full):
                continue
            rel = root + "/" + os.path.relpath(full, p).replace(os.sep, "/")
            if not accept_name(rel):
                continue
            try:
                if os.path.getsize(full) > MAX_FILE:
                    continue
                with open(full, "rb") as fh:
                    data = fh.read()
            except OSError:
                continue
            total += len(data)
            if total > MAX_TOTAL or len(out) >= MAX_FILES:
                return out
            f = make_file(rel, data)
            if f:
                out.append(f)
    return out


def sniff_ext(text: str) -> str:
    t = text.lstrip()
    if t.startswith("---") and re.search(r"^name\s*:", t, re.M):
        return ".md"
    first = t.split("\n", 1)[0]
    if first.startswith("#!"):
        if "python" in first:
            return ".py"
        if "node" in first:
            return ".js"
        return ".sh"
    if re.search(r"^\s*(import |from \w+ import |def \w+\()", t, re.M):
        return ".py"
    if re.search(r"^\s*(echo |set -e|if \[|for \w+ in |cd )", t, re.M):
        return ".sh"
    if re.match(r"^[\[{]", t):
        return ".json"
    if re.search(r"^[A-Za-z_][\w-]*:\s", t, re.M) and "#" not in first[:1]:
        return ".yaml"
    return ".md"


def from_text(name: str, text: str) -> list:
    text = text.replace("\r\n", "\n")
    ext = os.path.splitext(name)[1].lower()
    if ext not in TEXT_EXT:
        stem = name or "texte-colle"
        ext = sniff_ext(text)
        name = stem + ext
    if ext == ".md" and re.match(r"^\s*---\s*\n", text) and "SKILL" not in name.upper():
        fm, _ = parse_frontmatter(text)
        if "name" in fm:
            return [SrcFile(slugify(fm["name"]) + "/SKILL.md", text)]
    return [SrcFile(name, text)]


def scan_global() -> list:
    """Looks for skills (folders containing SKILL.md) in the usual locations."""
    found: list = []
    seen = set()
    for d in SCAN_DIRS:
        base = os.path.abspath(os.path.expanduser(d))
        if base in seen or not os.path.isdir(base):
            continue
        seen.add(base)
        for dp, dn, fn in os.walk(base):
            depth = dp[len(base):].count(os.sep)
            dn[:] = [x for x in dn if x not in SKIP_DIRS] if depth < 3 else []
            if any(x.lower() == "skill.md" for x in fn):
                found.append(dp)
                dn[:] = []
    return found


def group_units(files: list, origin: str = "") -> list:
    """Groups files into units: a folder containing SKILL.md, otherwise a folder of loose files."""
    units: list = []
    assigned: set = set()
    skill_dirs = sorted(
        {f.rel.rsplit("/", 1)[0] if "/" in f.rel else "" for f in files if f.base.lower() == "skill.md"},
        key=lambda d: (-d.count("/") - (1 if d else 0), d),
    )
    for d in skill_dirs:
        members = [f for f in files if f.rel not in assigned and (d == "" or f.rel.startswith(d + "/"))]
        if not members:
            continue
        for f in members:
            assigned.add(f.rel)
        skill = next((f for f in members if f.base.lower() == "skill.md" and (f.rel.rsplit("/", 1)[0] if "/" in f.rel else "") == d), None)
        fm = parse_frontmatter(skill.text)[0] if skill else {}
        label = fm.get("name") or (d.rsplit("/", 1)[-1] if d else (origin or "skill"))
        units.append(Unit(slugify(label), d or origin, sorted(members, key=lambda f: f.rel), True))
    loose: dict = {}
    for f in files:
        if f.rel in assigned:
            continue
        loose.setdefault(f.rel.rsplit("/", 1)[0] if "/" in f.rel else "", []).append(f)
    for d, members in sorted(loose.items()):
        members.sort(key=lambda f: f.rel)
        if len(members) == 1 or "/" not in d:
            for m in members:
                units.append(Unit(slugify(os.path.splitext(m.base)[0]), m.rel, [m]))
        else:
            label = d.rsplit("/", 1)[-1] if d else (origin or "groupe")
            units.append(Unit(slugify(label), d or origin, members))
    return units
