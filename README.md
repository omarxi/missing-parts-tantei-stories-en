# Missing Parts: The Tantei Stories Complete — English Translation (PSP)

An English fan-translation patch and modding toolkit for **Missing Parts: The Tantei Stories Complete** (`NPJH-50689`, PSP, v1.01).

## Screenshots

| Title Screen | Dialogue (Proportional VWF) | Investigation Menu |
| :---: | :---: | :---: |
| ![Title Screen](screenshots/title_screen.jpg) | ![Dialogue](screenshots/dialogue.jpg) | ![Investigation Menu](screenshots/investigation_menu.jpg) |

## What's Translated
- **All Story Scripts & Mail/BBS (`351` files / `267,460` lines):**
  - Episodes 1–6 (*Silent Music Box*, *Red Cameo*, *Entrusted Paper Knife*, *Scarred Teddy Bear*, *Pocket Watch of Doubt*, *Pendant of Memories*)
  - Bonus episodes (*Nothing Parts*, *Extra Parts*) & epilogues (`STS1`–`STS8`, `S_DEF`)
  - All in-game Mail / BBS messages (`STS1.MAO`–`STS8.MAO`, `S_DEF.MAO`)
- **Character Profiles, Speakers, Commands, Locations & Mail Lists:**
  - All `265` Character Profiles (`profiles.json`)
  - All `154` active speaker names, `9` investigation submenu headers (`Move`, `Talk`, `Ask`, `Check`, `Use`, `Look`, `Other`, `Memo`, `System`), `159` Move-menu locations, and `359` unique Email Subjects & Senders (`mails.json`) across `S1_DEF.TOB`–`S8_DEF.TOB` and `S_DEF.TOB`
- **All UI, Menu, Title, Jukebox & Story Graphics (`270+` textures & tilemaps):**
  - Title Screen menu (`TITLE2B.IMY`, `TITLE3B.IMY`), boot disclaimer (`ATTENT.MPB`), and Episode 6 spoiler warning (`S6WARNING.MPB`)
  - Investigation / Pause Command Menu & Profiles banner (`SYS01.IMY`), System / Settings screen (`SYS03.MPB`), `SKIP` indicator (`BTOEXIT.IMY`), and Mail browser UI (`MAIL1`–`MAIL5`)
  - CG Gallery notebook controls (`OCG_BG.MPB`) & `Unfiled` stamp (`OCG_PT.IMY`), plus all `27` Japanese Jukebox track title graphics in `MUSTTL.DAT`
  - Animated Episode 1–6 title cards (`TIT01`–`TIT02`, `TTL1`–`TTL6`), Detective Rank report card (`RANKBASE.MPB`), and all End Credits rolls (`ROLL7_1`–`5`, `ROLL_1`/`3`/`4`/`5_6`/`8`)
  - All readable investigation graphics: Episode 5 Detective Report (`REPORT.MPB` + `22` `REPO*` overlays), Episode 6 case notes (`32` `F_NOTE_*`), search queries (`BEYOND01`–`06`), story props (`SIGNBOARD`, `SOKOKU`, `MESSENGER`, `NAMECARD`, `KERUBEROS`), all `57` DD-Net News Archive articles (`NPAST01`–`27`, `NTOP*`) + `57` zoomed browser snapshots (`SN0WEB*`/`SN1WEB*`), and `27` in-game websites (`WEB*`, including the Episode 3 lullaby, underground BBS, MagaNet directory, Unsolved Case Files, and Episode 6 Banquet Castle riddle)
- **`EBOOT.BIN`, Typography & Engine Enhancements:**
  - `150` system/save/quit/unlock/mail-header/dialog/Jukebox/PSP Savedata strings translated
  - **Custom `Carlito-14` proportional English font (`MOJI_00.IMY`)** replacing all 94 full-width ASCII glyphs (used in dialogue, speakers, choices, profiles, and mail) plus baseline-aligned, overlap-free half-width ASCII glyphs for 8px fixed-width menus (Move/location lists)
  - **True per-character exact pixel-width VWF** (`O(1)` 164-byte lookup table in `EBOOT.BIN`) + **anti-collision auto-fit** that always preserves a `+1px` inter-character gap (minimum `70%` gentle horizontal scale on rare extra-long lines) so letters never collide or clump together
  - **Pixel-exact multi-line dialogue box rebalancing** across `6,546` multi-line boxes (`247` script files) so `99.6%+` of dialogue lines render at crisp 100% native scale
  - Data Install override disabled (`DATA2.DAT` → `DATA2.OFF`) so unpatched Data Install files on Memory Stick don't override patched menus/fonts

---

## How to Play (Patching the ISO)

You need a clean dump of the Japanese PSP ISO (**v1.01**, `NPJH-50689`).

### Verify Your Source ISO
- **File Size:** `1,607,630,848` bytes
- **SHA-1:** `d384f882a2969ad3e5025ed98f6c7a15af8e7b1c`
- **MD5:** `e85d86aea33c58c21aba820be8bace62`

### Apply the `.xdelta` Patch
1. Download `Missing_Parts_EN_v1.0.xdelta` from the **[Releases](../../releases)** page.
2. Open **[Delta Patcher](https://github.com/marco-calautti/DeltaPatcher/releases)** (Windows / macOS / Linux) or **xdeltaUI**.
3. Select your clean Japanese v1.01 ISO as **Original file** and `Missing_Parts_EN_v1.0.xdelta` as **XDelta patch**, then click **Apply patch**.
4. Load the patched ISO in **PPSSPP** or on real PSP hardware!

> **Note for PPSSPP users:** Start a fresh boot rather than loading an old save state from the Japanese ISO, as `EBOOT.BIN` code is cached in save states.

---

## Building From Source

Requires Python 3.8+, `Pillow`, a decrypted `NPJH50689_EBOOT.BIN`, and `DATA.DAT` extracted from the clean Japanese v1.01 ISO:

```bash
python3 tools/build_patch.py
```

### Repository Structure
- `tools/` — `PSPFS_V1` (`pspfs.py`), `STS*.DAT` (`sts_archive.py`), `.tob`/`.mao` (`tob.py`), `IMY\x00` with lossless native compression (`imy.py`), `MAP\x00`/`MAP\x01` tilemap codec (`mpb.py`), menu/font patchers (`patch_menus.py`), UI/title/Jukebox/credits/report/note patcher (`patch_graphics.py`), DD-Net news & website patcher (`patch_web_news.py`), speaker/command/mail/profile patcher (`patch_speakers.py`), `EBOOT.BIN` patcher (`patch_eboot.py`), and ISO builder (`build_patch.py`)
- `script_json/` — All translated `.tob` and `.mao` script JSONs
- `profiles.json` — Translated Character Profiles (`265` entries)
- `mails.json` — Translated in-game Email Subjects & Senders (`359` entries)
- `news_web_tl.json` — Translated DD-Net News Archive (`57` articles) & in-game Websites (`27` pages)
- `glossary.json` — Canonical character, location, and episode terminology
