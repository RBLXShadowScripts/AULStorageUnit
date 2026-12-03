#!/usr/bin/env python3
"""
Verify that app.zip is the whole game folder
============================================

Checks three things:
  1. every file in the game folder is in app.zip
  2. none of those files has a different size inside the zip
  3. app.zip has no extra files and is under GitHub's 2 GB per-asset limit

Usage (Windows example)
-----------------------
python verify_app_zip.py --zip "C:\\build\\app.zip" --game "C:\\build\\Among Us"

Needs Python 3.8 or newer. No extra packages.
"""

import argparse
import os
import sys
import zipfile

REQUIRED = [
    "Among Us.exe",
    "steam_appid.txt",
    "winmm.dll",
    "ShadowFix64.dll",
    "Among Us_Data/Plugins/x86_64/steam_api64.dll",
]
TWO_GB = 2 * 1024**3


def list_game_files(game):
    found = {}
    for root, dirs, names in os.walk(game):
        for name in names:
            full = os.path.join(root, name)
            rel = os.path.relpath(full, game).replace(os.sep, "/")
            found[rel] = os.path.getsize(full)
    return found


def main():
    p = argparse.ArgumentParser(description="Check that app.zip contains exactly the game folder.")
    p.add_argument("--zip", required=True, help="app.zip")
    p.add_argument("--game", required=True, help="the game folder that was zipped")
    args = p.parse_args()

    game = os.path.abspath(args.game)
    if not os.path.isdir(game):
        sys.exit(f"game folder not found: {game}")
    if not os.path.isfile(args.zip):
        sys.exit(f"zip not found: {args.zip}")

    size = os.path.getsize(args.zip)
    print(f"app.zip is {size / 1048576:.0f} MB")
    if size >= TWO_GB:
        sys.exit("app.zip is over GitHub's 2 GB limit for one release file")

    with zipfile.ZipFile(args.zip) as z:
        entries = {}
        for info in z.infolist():
            if info.is_dir():
                continue
            rel = info.filename.replace("\\", "/")
            entries[rel] = info.file_size

    game_files = list_game_files(game)

    missing = sorted(rel for rel in game_files if rel not in entries)
    extra = sorted(rel for rel in entries if rel not in game_files)
    wrong_size = sorted(
        rel for rel in game_files
        if rel in entries and entries[rel] != game_files[rel]
    )
    absent_required = [rel for rel in REQUIRED if rel not in entries]

    print(f"game folder: {len(game_files)} file(s) | app.zip: {len(entries)} file(s)")

    if missing:
        print(f"\nmissing from app.zip ({len(missing)}):")
        for rel in missing[:20]:
            print("  -", rel)
    if extra:
        print(f"\nextra in app.zip ({len(extra)}):")
        for rel in extra[:20]:
            print("  -", rel)
    if wrong_size:
        print(f"\nwrong size inside app.zip ({len(wrong_size)}):")
        for rel in wrong_size[:20]:
            print("  -", rel)
    if absent_required:
        print("\nrequired patch files missing from app.zip:")
        for rel in absent_required:
            print("  -", rel)

    if missing or extra or wrong_size or absent_required:
        sys.exit(1)

    print("ALL GOOD: app.zip is exactly the patched game folder")


if __name__ == "__main__":
    main()
