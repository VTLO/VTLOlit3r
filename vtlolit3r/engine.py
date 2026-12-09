"""Orchestration: selected units -> single SKILL.md + compliance check."""
from __future__ import annotations

from .extract import build_cap
from .lint import lint_package
from .render import HOMEPAGE, compose


def convert(units: list, exclude: dict | None = None, name: str = "", description: str = "",
            lang: str = "en", budget: int = 8000, code: str = "auto", homepage: str = HOMEPAGE,
            runtime: str = "text", intents: tuple = ()) -> dict:
    if not units:
        raise ValueError("No skill selected")
    exclude = exclude or {}
    caps = []
    for u in units:
        cap = build_cap(u, exclude.get(u.id, ()))
        if cap.body or cap.blocks or cap.refs or cap.steps:
            caps.append(cap)
    if not caps:
        raise ValueError("The selected sources are empty")
    r = compose(caps, name=name, description=description, lang=lang, budget=budget, code=code, homepage=homepage, runtime=runtime, intents=tuple(intents))
    r["lint"] = lint_package(r["files"], folder=r["name"], budget=budget)
    r["stats"] = {"chars": len(r["text"]), "lines": r["text"].count("\n") + 1, "caps": len(caps)}
    return r
