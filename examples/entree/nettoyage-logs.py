#!/usr/bin/env python3
"""Supprime les fichiers .log plus vieux que N jours dans un dossier."""
import argparse
import os
import time


def trouver(dossier, jours):
    """Liste les .log trop anciens."""
    limite = time.time() - jours * 86400
    return [os.path.join(dossier, f) for f in os.listdir(dossier)
            if f.endswith(".log") and os.path.getmtime(os.path.join(dossier, f)) < limite]


def main():
    """Point d'entrée en ligne de commande."""
    ap = argparse.ArgumentParser()
    ap.add_argument("dossier", help="dossier à nettoyer")
    ap.add_argument("--jours", type=int, default=30, help="âge minimal en jours")
    ap.add_argument("--dry-run", action="store_true", help="afficher sans supprimer")
    a = ap.parse_args()
    for f in trouver(a.dossier, a.jours):
        print(f)
        if not a.dry_run and os.environ.get("LOG_CLEAN_CONFIRM") == "1":
            os.remove(f)


if __name__ == "__main__":
    main()
