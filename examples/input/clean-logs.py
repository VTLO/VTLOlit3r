#!/usr/bin/env python3
"""Deletes .log files older than N days in a folder."""
import argparse
import os
import time


def find_old(folder, days):
    """List the .log files that are too old."""
    limit = time.time() - days * 86400
    return [os.path.join(folder, f) for f in os.listdir(folder)
            if f.endswith(".log") and os.path.getmtime(os.path.join(folder, f)) < limit]


def main():
    """Command-line entry point."""
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="folder to clean")
    ap.add_argument("--days", type=int, default=30, help="minimum age in days")
    ap.add_argument("--dry-run", action="store_true", help="print without deleting")
    a = ap.parse_args()
    for f in find_old(a.folder, a.days):
        print(f)
        if not a.dry_run and os.environ.get("LOG_CLEAN_CONFIRM") == "1":
            os.remove(f)


if __name__ == "__main__":
    main()
