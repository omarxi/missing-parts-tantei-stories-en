"""Extract all scenario (.tob) and mail (.mao) scripts to JSON."""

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


def _dump_json(out_path: str, source_name: str, refs) -> int:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    payload = {
        "source": source_name,
        "lines": [
            {
                "id": r.ref_id,
                "kind": r.kind,
                "jp": r.text,
                "en": "",
            }
            for r in refs
        ],
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return len(refs)


def main() -> None:
    total_files = 0
    total_lines = 0
    total_chars = 0

    for arc_name in STS_ARCHIVES:
        arc_bytes = pspfs.read_file(DATA_DAT, arc_name)
        arc_dir = os.path.join(OUT_DIR, arc_name.replace(".DAT", ""))
        arc_lines = 0
        for sub_name, sub_bytes in sts_archive.unpack_sts(arc_bytes):
            refs = tob.extract_strings(sub_bytes)
            if not refs:
                continue
            out_path = os.path.join(arc_dir, f"{sub_name}.json")
            n = _dump_json(out_path, f"{arc_name}/{sub_name}", refs)
            total_files += 1
            total_lines += n
            arc_lines += n
            total_chars += sum(len(r.text) for r in refs)
        print(f"  {arc_name:<12}: {arc_lines:6d} lines")

    mao_dir = os.path.join(OUT_DIR, "MAO")
    mao_lines = 0
    for mao_name in MAO_FILES:
        mao_bytes = pspfs.read_file(DATA_DAT, mao_name)
        refs = tob.extract_strings(mao_bytes)
        if not refs:
            continue
        out_path = os.path.join(mao_dir, f"{mao_name}.json")
        n = _dump_json(out_path, mao_name, refs)
        total_files += 1
        total_lines += n
        mao_lines += n
        total_chars += sum(len(r.text) for r in refs)
    print(f"  {'MAO files':<12}: {mao_lines:6d} lines")
    print(f"\nTotal: {total_files} files, {total_lines} lines, {total_chars:,} characters")


if __name__ == "__main__":
    main()
