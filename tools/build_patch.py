"""Rebuild translated .tob/.mao scripts into DATA.DAT and patch a copy of the ISO."""

import json
import os
import shutil
import struct
import sys
from typing import Dict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch_eboot
import patch_graphics
import patch_menus
import patch_speakers
import patch_web_news
import pspfs
import sts_archive
import tob

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG_ISO = os.path.join(BASE_DIR, "Missing Parts - The Tantei Stories Complete (Japan) (v1.01).iso")
ORIG_DATA_DAT = os.path.join(BASE_DIR, "extracted/PSP_GAME/USRDIR/DATA.DAT")
JSON_DIR = os.path.join(BASE_DIR, "script_json")
OUT_DIR = os.path.join(BASE_DIR, "patched")
OUT_DATA_DAT = os.path.join(OUT_DIR, "DATA.DAT")
OUT_ISO = os.path.join(OUT_DIR, "Missing_Parts_EN.iso")

STS_ARCHIVES = [f"STS{i}.DAT" for i in range(1, 9)] + ["S_DEF.DAT"]
MAO_FILES = [f"STS{i}.MAO" for i in range(1, 9)] + ["S_DEF.MAO"]


MAX_SAY_LEN = 54


def _load_translations(json_path: str) -> Dict[int, str]:
    if not os.path.exists(json_path):
        return {}
    with open(json_path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    out: Dict[int, str] = {}
    for line in payload.get("lines", []):
        en = line.get("en")
        if not en:
            continue
        if line.get("kind") == "say" and len(en) > MAX_SAY_LEN:
            print(
                f"WARNING: {os.path.basename(json_path)} id={line['id']} "
                f"exceeds {MAX_SAY_LEN} chars ({len(en)}): {en!r}"
            )
        out[int(line["id"])] = en
    return out


def _find_iso_file_record(iso_f, target_lba: int, target_size: int) -> int:
    """Locate the ISO9660 directory record offset for DATA.DAT by LBA and size."""
    # Scan first 256 sectors (512 KB) for the both-endian LBA+size pattern
    needle = struct.pack("<II", target_lba, target_lba)  # not adjacent in ISO9660
    # In ISO9660 directory record:
    # +2..+9: LBA (LE u32, BE u32)
    # +10..+17: Size (LE u32, BE u32)
    lba_be_le = struct.pack("<I", target_lba) + struct.pack(">I", target_lba)
    sz_be_le = struct.pack("<I", target_size) + struct.pack(">I", target_size)
    pattern = lba_be_le + sz_be_le

    iso_f.seek(0)
    head = iso_f.read(512 * 1024)
    idx = head.find(pattern)
    if idx == -1:
        raise RuntimeError("Could not locate DATA.DAT ISO9660 directory record")
    return idx - 2  # start of directory record


def build_patched_data_dat() -> Dict[str, bytes]:
    replacements: Dict[str, bytes] = {}
    modified_scripts = 0

    for arc_name in STS_ARCHIVES:
        arc_dir = os.path.join(JSON_DIR, arc_name.replace(".DAT", ""))
        arc_bytes = pspfs.read_file(ORIG_DATA_DAT, arc_name)
        items = sts_archive.unpack_sts(arc_bytes)
        new_items = []
        arc_changed = False

        for sub_name, sub_bytes in items:
            tl = _load_translations(os.path.join(arc_dir, f"{sub_name}.json"))
            if tl:
                new_items.append((sub_name, tob.rebuild_tob(sub_bytes, tl)))
                arc_changed = True
                modified_scripts += 1
            else:
                new_items.append((sub_name, sub_bytes))

        if arc_changed:
            replacements[arc_name] = sts_archive.pack_sts(new_items)

    mao_dir = os.path.join(JSON_DIR, "MAO")
    for mao_name in MAO_FILES:
        tl = _load_translations(os.path.join(mao_dir, f"{mao_name}.json"))
        if tl:
            mao_bytes = pspfs.read_file(ORIG_DATA_DAT, mao_name)
            replacements[mao_name] = tob.rebuild_tob(mao_bytes, tl)
            modified_scripts += 1

    # Patch all speaker name tables in S1_DEF.TOB..S8_DEF.TOB and S_DEF.TOB strictly in-place
    for i in range(1, 9):
        arc_name = f"STS{i}.DAT"
        arc_bytes = replacements.get(arc_name) or pspfs.read_file(ORIG_DATA_DAT, arc_name)
        used_ids = set()
        for _, sub_b in sts_archive.unpack_sts(arc_bytes):
            if len(sub_b) < 32:
                continue
            txt_off = struct.unpack("<I", sub_b[16:20])[0]
            pc = tob._find_bytecode_start(sub_b, txt_off)
            while pc < txt_off:
                n = sub_b[pc]
                if n == 0 or pc + n * 2 > txt_off:
                    break
                if n == 2 and sub_b[pc + 1] == 0x39:
                    used_ids.add(struct.unpack("<H", sub_b[pc + 2 : pc + 4])[0])
                pc += n * 2
        def_name = f"S{i}_DEF.TOB"
        replacements[def_name] = patch_speakers.patch_def_tob(
            pspfs.read_file(ORIG_DATA_DAT, def_name), priority_ids=used_ids
        )
    replacements["S_DEF.TOB"] = patch_speakers.patch_def_tob(
        pspfs.read_file(ORIG_DATA_DAT, "S_DEF.TOB")
    )

    # Patch title screen & investigation/pause menu IMY textures + baseline-aligned font sheet
    replacements["TITLE2B.IMY"] = patch_menus.patch_title_imy(
        pspfs.read_file(ORIG_DATA_DAT, "TITLE2B.IMY"), is_glow=False
    )
    replacements["TITLE3B.IMY"] = patch_menus.patch_title_imy(
        pspfs.read_file(ORIG_DATA_DAT, "TITLE3B.IMY"), is_glow=True
    )
    replacements["SYS01.IMY"] = patch_menus.patch_sys01_imy(
        pspfs.read_file(ORIG_DATA_DAT, "SYS01.IMY")
    )
    replacements["BTOEXIT.IMY"] = patch_menus.patch_btoexit_imy(
        pspfs.read_file(ORIG_DATA_DAT, "BTOEXIT.IMY")
    )
    replacements["MAIL3.IMY"] = patch_menus.patch_mail3_imy(
        pspfs.read_file(ORIG_DATA_DAT, "MAIL3.IMY")
    )
    replacements["SYS03.MPB"] = patch_menus.patch_sys03_mpb(
        pspfs.read_file(ORIG_DATA_DAT, "SYS03.MPB")
    )
    dec_eboot_path = os.path.join(BASE_DIR, "NPJH50689_EBOOT.BIN")
    if os.path.exists(dec_eboot_path):
        with open(dec_eboot_path, "rb") as ef:
            eboot_raw = ef.read()
        replacements["MOJI_00.IMY"] = patch_menus.patch_moji00_imy(
            pspfs.read_file(ORIG_DATA_DAT, "MOJI_00.IMY"),
            eboot_raw,
            pspfs.read_file(ORIG_DATA_DAT, "MOJI.INB"),
        )

    # Patch all remaining UI screens, title cards, Jukebox titles (MUSTTL.DAT), credits,
    # reports, case notes, props, DD-Net news archive articles, snapshots, and websites.
    print("Patching UI, title cards, Jukebox, credits, reports, notes, and props...")
    replacements.update(patch_graphics.patch_all_graphics(ORIG_DATA_DAT))
    print("Patching DD-Net news archive, zoomed snapshots, and in-game websites...")
    replacements.update(patch_web_news.patch_all_web_news(ORIG_DATA_DAT))

    print(f"Modified {modified_scripts} script/mail files + speaker/mail tables across {len(replacements)} archives/assets.")
    pspfs.repack(ORIG_DATA_DAT, OUT_DATA_DAT, replacements)
    return replacements


def patch_iso() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    orig_dat_size = os.path.getsize(ORIG_DATA_DAT)
    new_dat_size = os.path.getsize(OUT_DATA_DAT)
    orig_lba = 90176  # 0xb020000 // 2048

    print(f"Copying ISO to {OUT_ISO}...")
    shutil.copy2(ORIG_ISO, OUT_ISO)

    with open(OUT_ISO, "r+b") as f, open(OUT_DATA_DAT, "rb") as df:
        rec_off = _find_iso_file_record(f, orig_lba, orig_dat_size)
        # In the original ISO, DATA.DAT is at LBA 90176 and the next file (movie/ed2.pmf)
        # starts at LBA 442560, leaving 18.16 MB of zero padding (721,682,432 bytes total).
        # Writing DATA.DAT in-place keeps the ISO at its original 1.60 GB size (< 2 GB)
        # and completely overwrites the original Japanese DATA.DAT.
        max_inplace_size = (442560 - orig_lba) * 2048
        if new_dat_size <= max_inplace_size:
            new_lba = orig_lba
            f.seek(new_lba * 2048)
            shutil.copyfileobj(df, f)
            rem = max_inplace_size - new_dat_size
            if rem > 0:
                f.write(b"\x00" * rem)
        else:
            f.seek(0, os.SEEK_END)
            end_pos = f.tell()
            aligned_end = (end_pos + 2047) & ~2047
            if aligned_end > end_pos:
                f.write(b"\x00" * (aligned_end - end_pos))
            new_lba = aligned_end // 2048
            shutil.copyfileobj(df, f)
            total_end = f.tell()
            aligned_total = (total_end + 2047) & ~2047
            if aligned_total > total_end:
                f.write(b"\x00" * (aligned_total - total_end))
            # Update PVD VolumeSpaceSize at sector 16 + 80
            vol_sectors = aligned_total // 2048
            f.seek(16 * 2048 + 80)
            f.write(struct.pack("<I", vol_sectors) + struct.pack(">I", vol_sectors))

        # Update ISO9660 directory record LBA and Size
        f.seek(rec_off + 2)
        f.write(struct.pack("<I", new_lba) + struct.pack(">I", new_lba))
        f.write(struct.pack("<I", new_dat_size) + struct.pack(">I", new_dat_size))

        # Patch decrypted EBOOT.BIN in-place at LBA 544 if available
        dec_eboot = os.path.join(BASE_DIR, "NPJH50689_EBOOT.BIN")
        if os.path.exists(dec_eboot):
            with open(dec_eboot, "rb") as ef:
                patched_eboot = patch_eboot.patch_eboot_bytes(ef.read())
            f.seek(544 * 2048)
            f.write(patched_eboot)
            print(f"Patched EBOOT.BIN ({len(patched_eboot)} bytes) at LBA=544.")

    print(f"Patched ISO ready: {OUT_ISO} (DATA.DAT LBA={new_lba}, size={new_dat_size})")


def main() -> None:
    build_patched_data_dat()
    patch_iso()


if __name__ == "__main__":
    main()
