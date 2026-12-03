#!/usr/bin/env python3
"""
Steam Guard code generator
==========================

Turns the mobile authenticator "shared secret" into the 5 character code
SteamCMD asks for. This is the same code the Steam mobile app shows.

Usage (Windows example)
-----------------------
set STEAM_SHARED_SECRET=the-base64-secret
python steam_guard.py

or pass it directly:
python steam_guard.py "the-base64-secret"

Needs Python 3.8 or newer. No extra packages.
"""

import base64
import hashlib
import hmac
import os
import struct
import sys
import time

ALPHABET = "23456789BCDFGHJKMNPQRTVWXY"


def generate(shared_secret, timestamp=None):
    """Return the 5 character Steam Guard code for a moment in time."""
    key = base64.b64decode(shared_secret.strip())
    counter = int(time.time() if timestamp is None else timestamp) // 30
    message = struct.pack(">Q", counter)
    digest = hmac.new(key, message, hashlib.sha1).digest()

    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF

    code = []
    for _ in range(5):
        code.append(ALPHABET[value % len(ALPHABET)])
        value //= len(ALPHABET)
    return "".join(code)


def main():
    secret = os.environ.get("STEAM_SHARED_SECRET", "").strip()
    if not secret and len(sys.argv) > 1:
        secret = sys.argv[1].strip()
    if not secret:
        sys.exit("give me the shared secret (STEAM_SHARED_SECRET or the first argument)")

    try:
        code = generate(secret)
    except Exception as e:
        sys.exit(f"that shared secret doesn't look right ({type(e).__name__})")

    print(code)


if __name__ == "__main__":
    main()
