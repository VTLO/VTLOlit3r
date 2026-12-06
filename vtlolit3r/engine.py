"""Orchestration : unités sélectionnées -> SKILL.md unique + contrôle de conformité."""
from __future__ import annotations

from .extract import build_cap
from .lint import lint
from .render import HOMEPAGE, compose


def convert(units: list, exclude: dict | None = None, name: str = "", description: str = "",
            lang: str = "fr", budget: int = 8000, code: str = "auto", homepage: str = HOMEPAGE) -> dict:
    if not units:
        raise ValueError("Aucune skill sélectionnée")
    exclude = exclude or {}
    caps = []
    for u in units:
        cap = build_cap(u, exclude.get(u.id, ()))
        if cap.body or cap.blocks or cap.refs or cap.steps:
            caps.append(cap)
    if not caps:
        raise ValueError("Les sources sélectionnées sont vides")
    r = compose(caps, name=name, description=description, lang=lang, budget=budget, code=code, homepage=homepage)
    r["lint"] = lint(r["text"], folder=r["name"], budget=budget)
    r["stats"] = {"chars": len(r["text"]), "lines": r["text"].count("\n") + 1, "caps": len(caps)}
    return r
