#!/usr/bin/env python3
"""
Verify that CleanPatch.zip really landed on top of the game folder
==================================================================

Every file inside CleanPatch.zip must exist in the game folder with exactly
the same bytes. If one is missing or different, the patch didn't replace it
and the release would be built on the wrong files.

Usage (Windows example)
-----------------------
python verify_clean_patch.py --zip "CleanPatch.zip" --game "C:\\build\\Among Us"

Needs Python 3.8 or newer. No extra packages.
"""

import argparse
import hashlib
import os
import sys
import zipfile

CHUNK = 1024 * 1024


def sha256_stream(stream):
    h = hashlib.sha256()
    while True:
        chunk = stream.read(CHUNK)
        if not chunk:
            break
        h.update(chunk)
    return h.hexdigest()


def sha256_file(path):
    with open(path, "rb") as f:
        return sha256_stream(f)


def main():
    p = argparse.ArgumentParser(description="Check that CleanPatch.zip was applied to the game folder.")
    p.add_argument("--zip", required=True, help="CleanPatch.zip")
    p.add_argument("--game", required=True, help="the game folder the patch was extracted into")
    args = p.parse_args()

    game = os.path.abspath(args.game)
    if not os.path.isdir(game):
        sys.exit(f"game folder not found: {game}")

    problems = []
    checked = 0

    with zipfile.ZipFile(args.zip) as z:
        for info in z.infolist():
            rel = info.filename.replace("\\", "/")
            if info.is_dir() or rel.endswith("/"):
                continue

            parts = [part for part in rel.split("/") if part]
            if not parts or any(part in (".", "..") for part in parts):
                problems.append((rel, "unsafe path inside the patch zip"))
                continue

            target = os.path.join(game, *parts)
            if not os.path.isfile(target):
                problems.append((rel, "missing from the game folder"))
                continue
            if os.path.getsize(target) != info.file_size:
                problems.append(
                    (rel, f"wrong size (game {os.path.getsize(target)} bytes, patch {info.file_size} bytes)")
                )
                continue

            with z.open(info) as f:
                wanted = sha256_stream(f)
            got = sha256_file(target)
            if got != wanted:
                problems.append((rel, "different contents, the patch did not win"))
                continue

            checked += 1

    print(f"checked {checked} patch file(s) against {game}")
    if problems:
        print()
        print(f"PROBLEMS FOUND: {len(problems)}")
        for rel, why in problems:
            print(f"  - {rel}: {why}")
        sys.exit(1)

    print("ALL GOOD: every CleanPatch file is in place")


if __name__ == "__main__":
    main()
