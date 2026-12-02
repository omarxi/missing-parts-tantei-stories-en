# Missing Parts: The Tantei Stories Complete — English Translation (PSP)

An English fan-translation patch and modding toolkit for **Missing Parts: The Tantei Stories Complete** (`NPJH-50689`, PSP, v1.01).

## Screenshots

| Title Screen | Dialogue (Proportional VWF) | Investigation Menu |
| :---: | :---: | :---: |
| ![Title Screen](screenshots/title_screen.jpg) | ![Dialogue](screenshots/dialogue.jpg) | ![Investigation Menu](screenshots/investigation_menu.jpg) |

## What's Translated
- **All Story Scripts & Mail/BBS (`351` files / `267,460` lines):**
  - Episodes 1–6 (*Silent Music Box*, *Red Cameo*, *Entrusted Paper Knife*, *Scarred Teddy Bear*, *Lost Pocket Watch*, *Memory Pendant*)
  - Bonus episodes (*Nothing Parts*, *Extra Parts*) & epilogues (`STS1`–`STS8`, `S_DEF`)
  - All in-game Mail / BBS messages (`STS1.MAO`–`STS8.MAO`, `S_DEF.MAO`)
- **Character Profiles, Speakers & Locations:**
  - All `259` Character Profiles (`profiles.json`)
  - All `154` active speaker names & `159` Move-menu locations across `S1_DEF.TOB`–`S8_DEF.TOB` and `S_DEF.TOB`
- **UI & Menu Graphics:**
  - Title Screen menu (`TITLE2B.IMY`, `TITLE3B.IMY`)
  - Investigation / Pause Command Menu (`SYS01.IMY`)
  - System / Settings screen (`SYS03.MPB`)
  - `SKIP` indicator (`BTOEXIT.IMY`) & Mail Inbox/Sent headers (`MAIL3.IMY`)
- **`EBOOT.BIN` & Engine Enhancements:**
  - `137` system/save/quit/unlock/Jukebox/PSP Savedata strings translated
  - **9-class proportional VWF** (variable-width font) + **anti-stretch / dynamic horizontal auto-fit** so English lines fit cleanly inside dialogue boxes without clipping
  - **Baseline-aligned `MOJI_00.IMY`** font sheet (`Q, g, j, p, q, y` aligned with adjacent characters)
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
- `tools/` — `PSPFS_V1` (`pspfs.py`), `STS*.DAT` (`sts_archive.py`), `.tob`/`.mao` (`tob.py`), `IMY\x00` (`imy.py`), menu/font patchers (`patch_menus.py`), speaker/profile patcher (`patch_speakers.py`), `EBOOT.BIN` patcher (`patch_eboot.py`), and ISO builder (`build_patch.py`)
- `script_json/` — All translated `.tob` and `.mao` script JSONs
- `profiles.json` — Translated Character Profiles
- `glossary.json` — Canonical character, location, and episode terminology
