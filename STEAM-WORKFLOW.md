# Steam Blob Delivery

This is the new release workflow: `steam-blob-delivery.yml`.

It replaces the old "download the itch zip, patch the metadata, zip it again"
flow for Steam builds. The old `blob-delivery-service.yml` is still there for
itch builds; this one is the Steam one.

## What it does, in order

1. Gets a **clean** Among Us build from Steam.
   - newest public build, or
   - one exact old depot manifest.
2. Extracts `CleanPatch.zip` on top of it. This replaces the files it contains,
   same as dragging the zip contents over the folder in Windows.
3. Builds the normal `manifest-<version>.json` + `manifest.json` + `versions.json`
   and the compressed `blobs/`.
4. Builds **`app.zip` = the entire patched game folder**, strongest LZMA
   (`-tzip -mm=LZMA -mx=9 -md=256m -mfb=273`).
5. Creates/updates the GitHub release:
   - uploads the new/changed blobs
   - uploads `app.zip`
6. Checks every link in the manifest, then commits the manifests.

`app.zip` is **not** in the manifest. It is just a full-game download next to
the blobs. The manifest stays the normal per-file update system.

## One-time setup

### 1. Commit `CleanPatch.zip`

The workflow reads it from the repo root:

```bat
git add CleanPatch.zip tools/steam_guard.py tools/verify_clean_patch.py tools/verify_app_zip.py .github/workflows/steam-blob-delivery.yml STEAM-WORKFLOW.md
git commit -m "steam release workflow + clean patch"
git push
```

### 2. Add the repo secrets

GitHub repo -> Settings -> Secrets and variables -> Actions -> New repository secret.

| Secret | What it is | Required |
| --- | --- | --- |
| `SteamUsername` | the Steam account name that owns Among Us | yes for Steam |
| `SteamPassword` | that account's password | yes for Steam |
| `SteamSharedSecret` | the mobile authenticator `shared_secret` (base64) | yes if the account uses the Steam mobile authenticator |
| `SteamGuardCode` | an email guard code (about 10 minutes of life) | only if you use email guard instead |
| `BlobFatherSeed` | the same seed the old workflow already uses | yes |

The old workflow's other secrets (`StupidDownloadlink`, etc.) are not used by
this one.

### 3. Steam Guard (you said your account uses the mobile app)

GitHub's runner is a brand new device, so Steam asks for a Guard code at login.
A mobile code changes every 30 seconds, and a workflow takes longer than that to
boot, so **pasting the code from your phone usually expires before SteamCMD uses
it**. `steam_guard_code` exists as a fallback, but it is unreliable.

The reliable way is to give the workflow the account's **`shared_secret`** once.
That is the base64 key behind the 6-character mobile code. `tools/steam_guard.py`
turns it into a fresh code at login time, so it never expires.

You have two ways to get it:

#### A. Move the authenticator to your PC once (works on any phone)

1. In the Steam mobile app open **Steam Guard** and choose **Remove Authenticator**.
   Write down the **revocation code** it shows you. Keep it.
2. On your PC install **Steam Desktop Authenticator** (SDA) or
   **steamguard-cli** (`steamguard setup`). Log in with email Steam Guard.
   The tool will tell you the account still has an authenticator; remove it in
   the app as in step 1 if you have not already.
3. Let the tool create the authenticator. It writes a file:
   - SDA: `maFiles\<account>.maFile`
   - steamguard-cli: `%APPDATA%\steamguard-cli\maFiles\<account>.maFile`
4. Open that file in Notepad and copy the value of `"shared_secret"`.
5. Paste it into the `SteamSharedSecret` repo secret.

Now the code lives on your PC, not your phone. **Back up the `maFiles` folder and
your revocation code** — that file is your authenticator now, and losing it means
going through Steam support. The phone app will stop showing codes.

You can sanity check locally before trusting it:

```bat
set STEAM_SHARED_SECRET=paste-the-base64-value-here
python tools\steam_guard.py
```

It should print the same code the tool shows (or the phone app, before you move it).

#### B. Rooted Android only

With root, read:

```
/data/data/com.valvesoftware.android.steam.community/files/Steamguard-<your-steamid64>
```

It is a JSON file; copy its `shared_secret`. No need to move the authenticator.

#### Fallbacks

- **Email Steam Guard:** if you switch the account to email codes, put the current
  code in `SteamGuardCode` (email codes last much longer, about 10 minutes).
- **Paste at run time:** fill the `steam_guard_code` box when you dispatch. Expect
  it to expire; retry a few times or use one of the above.

If the account has no Steam Guard at all, leave all of them empty.


### 4. Which account?

Use a **separate Steam account that owns Among Us**, not your main account if
you can. Steam only allows one login per account at a time, so a CI login can
kick your normal Steam client offline, and your normal Steam client can break a
CI run.

Also, putting account credentials in any automation is your call and is subject
to Steam's terms. If you do not want that, see "If you do not want Steam
credentials" at the bottom.

## How to run it

Actions -> **Steam Blob Delivery** -> Run workflow.

Inputs:

| Input | Meaning |
| --- | --- |
| `version` | release tag and `manifest-<version>.json` name, e.g. `20I`. Same rules as before: letters/numbers start, then letters/numbers/`.`/`-`/`_`. |
| `source` | `steam (newest public build)`, `steam (exact depot manifest)`, or `link (direct zip/rar url)` |
| `manifest_id` | only for exact-manifest mode. The Steam **depot 945361** manifest id. |
| `link` | only for link mode. A direct URL to a clean game zip/rar. |
| `branch` | newest mode only. `public`, `public-beta`, `public-previous`, ... |
| `steam_guard_code` | optional last-resort: paste the code from the phone app and dispatch immediately. It often expires before login; use `SteamSharedSecret` instead. |
| `base_manifest` | `latest` (default) = use the newest version in `versions.json` as the base. `none` = build a fresh full base. Or type a file name like `manifest-20I.json`. |
| `mark_as_latest` | updates `versions.json` "latest". Uncheck when re-pushing an old version. |

### Newest Steam build

Pick `steam (newest public build)`, leave `manifest_id` empty, set `branch` to
`public`.

### Old Steam build

1. Open <https://steamdb.info/depot/945361/manifests/>.
2. Copy the manifest id for the build you want (a long number).
3. Pick `steam (exact depot manifest)` and paste it into `manifest_id`.
4. Set `version` to whatever you want that release called.

Steam can block very old manifests. If that happens, the workflow fails and the
SteamCMD log tells you.

## Reset: wipe the old manifests, make the new build the base

You asked for this, so here is the exact order. It is a one-time reset.

1. Delete the manifest files and the version list, then push:

   ```bat
   git rm manifest*.json versions.json
   git commit -m "wipe manifests, restarting on a new base"
   git push
   ```

   Leave the old GitHub releases alone. Their blobs cost nothing and deleting
   them is not required. (If you later want a totally clean releases page, you
   can delete the old releases by hand, but do not delete the new base after
   step 2.)

2. Run the workflow once with:

   | Input | Value |
   | --- | --- |
   | `version` | the new build, e.g. `20I` |
   | `source` | `steam (newest public build)` |
   | `base_manifest` | leave it as `latest` |
   | `mark_as_latest` | checked |

   Because `versions.json` is gone, `latest` resolves to nothing, so the workflow
   uploads **every** file. That release is now the full base. It also creates a
   fresh `versions.json` whose `latest` is `20I`.

3. Every run after that: leave `base_manifest` on `latest`. It now resolves to
   `manifest-20I.json`, so only files that changed since `20I` get uploaded.

**Never delete the release created in step 2, and never delete
`manifest-<that version>.json`.** Everything else links its unchanged files back
to it.

Trade-off: wiping `versions.json` also wipes the old version list, so the launcher
will only show the new version. If you want the old versions still listed, keep
`versions.json` and the old manifest files, and run step 2 with
`base_manifest: none` instead. The old entries will only work while their
manifest files still exist.


## What lands where

- **Release assets:** every new/changed blob (`*.xz` or `*.bin`) **plus**
  `app.zip`.
- **Repo:** `manifest.json`, `manifest-<version>.json`, `versions.json`.

A fresh player downloading everything through the manifest gets the same files
as `app.zip`, just split up and compressed per file. `app.zip` is the "download
the whole patched game in one file" option:

```
https://github.com/RBLXShadowScripts/AULStorageUnit/releases/download/<version>/app.zip
```

## Things to know

- **Never delete the current base release.** With the default `base_manifest:
  latest`, every release points its unchanged files at the newest one, and
  `versions.json` is the chain. Deleting the latest release or its manifest
  breaks the ones after it.
- The first run after a wipe is a big upload because nothing is online yet. That
  is expected. Every later run only uploads changed files plus `app.zip`.
- GitHub caps one release asset at 2 GB. `app.zip` is checked before upload.
- The manifest generator still compares against `base_manifest`, so a release
  only uploads files that differ from the base. `app.zip` is always the full game.
- The workflow removes SteamCMD bookkeeping (`steamapps`, `*.acf`) before scanning,
  so it does not end up in the manifest or `app.zip`.
- `CleanPatch.zip` is verified after extraction: every file in it must exist in
  the game folder with the exact same bytes, otherwise the run fails.
- `app.zip` is verified too: every file in the game folder must be in the zip
  with the same size, and the obvious patch files must be present.

## If you do not want Steam credentials

GitHub's cloud runners cannot see your PC, so "Steam" means logging in to Steam
from the runner. If you do not want that:

- use `link` mode and upload a clean build zip somewhere first, or
- run the same steps on a **self-hosted runner** on your PC, where the Steam
  library already exists, or
- run a small local script that copies `G:\SteamLibrary\steamapps\common\Among Us`,
  applies the patch, builds the manifest + `app.zip`, and uploads with `gh`.

The last two avoid putting your Steam password in GitHub. They do require your
PC to be on when you cut a release.
