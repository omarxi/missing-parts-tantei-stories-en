"""Re-extract .tob/.mao with op=0x49 choices included while preserving all existing 'en' translations."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pspfs
import sts_archive
import tob

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DAT = os.path.join(BASE_DIR, "extracted/PSP_GAME/USRDIR/DATA.DAT")
OUT_DIR = os.path.join(BASE_DIR, "script_json")

STS_ARCHIVES = [f"STS{i}.DAT" for i in range(1, 9)] + ["S_DEF.DAT"]
MAO_FILES = [f"STS{i}.MAO" for i in range(1, 9)] + ["S_DEF.MAO"]


def merge_file(json_path: str, source_name: str, raw_bytes: bytes) -> int:
    refs = tob.extract_strings(raw_bytes)
    if not refs:
        return 0

    old_lines = []
    if os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            old_lines = json.load(f).get("lines", [])

    # Match old_lines in order against refs (skipping newly added op=0x49)
    old_idx = 0
    new_lines = []
    preserved = 0
    added = 0

    for r in refs:
        en = ""
        if old_idx < len(old_lines):
            ol = old_lines[old_idx]
            if ol["kind"] == r.kind and ol["jp"] == r.text:
                en = ol.get("en", "")
                if en:
                    preserved += 1
                old_idx += 1
            else:
                added += 1
        else:
            added += 1

        new_lines.append({"id": r.ref_id, "kind": r.kind, "jp": r.text, "en": en})

    assert old_idx == len(old_lines), (
        f"Alignment mismatch in {source_name}: matched {old_idx}/{len(old_lines)}"
    )

    os.makedirs(os.path.dirname(json_path), exist_ok=True)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"source": source_name, "lines": new_lines}, f, ensure_ascii=False, indent=2)
    return added


def main() -> None:
    total_added = 0
    for arc_name in STS_ARCHIVES:
        arc_bytes = pspfs.read_file(DATA_DAT, arc_name)
        arc_dir = os.path.join(OUT_DIR, arc_name.replace(".DAT", ""))
        for sub_name, sub_bytes in sts_archive.unpack_sts(arc_bytes):
            total_added += merge_file(
                os.path.join(arc_dir, f"{sub_name}.json"),
                f"{arc_name}/{sub_name}",
                sub_bytes,
            )

    mao_dir = os.path.join(OUT_DIR, "MAO")
    for mao_name in MAO_FILES:
        mao_bytes = pspfs.read_file(DATA_DAT, mao_name)
        total_added += merge_file(
            os.path.join(mao_dir, f"{mao_name}.json"),
            mao_name,
            mao_bytes,
        )

    print(f"Merged op=0x49 choices cleanly! Added {total_added} choice lines, preserved 100% of existing translations.")


if __name__ == "__main__":
    main()
