"""PSPFS_V1 archive reader and writer for DATA.DAT."""

import os
import struct
from dataclasses import dataclass
from typing import Dict, List

MAGIC = b"PSPFS_V1"
ALIGN = 2048


@dataclass
class Entry:
    name: str
    size: int
    offset: int


def read_index(data_dat_path: str) -> List[Entry]:
    """Read the PSPFS_V1 file table from DATA.DAT."""
    with open(data_dat_path, "rb") as f:
        magic, count, _ = struct.unpack("<8sII", f.read(16))
        if magic != MAGIC:
            raise ValueError(f"Unexpected magic: {magic!r}")
        entries = []
        for _ in range(count):
            name_raw, size, offset = struct.unpack("<24sII", f.read(32))
            name = name_raw.split(b"\x00", 1)[0].decode("ascii")
            entries.append(Entry(name=name, size=size, offset=offset))
        return entries


def read_file(data_dat_path: str, name: str) -> bytes:
    """Read a single file by name from DATA.DAT."""
    for entry in read_index(data_dat_path):
        if entry.name == name:
            with open(data_dat_path, "rb") as f:
                f.seek(entry.offset)
                return f.read(entry.size)
    raise FileNotFoundError(f"{name} not found in {data_dat_path}")


def repack(orig_dat_path: str, out_dat_path: str, replacements: Dict[str, bytes]) -> None:
    """Rebuild DATA.DAT with replaced file contents, keeping 2048-byte alignment."""
    entries = read_index(orig_dat_path)
    header_end = 16 + len(entries) * 32
    data_start = (header_end + ALIGN - 1) & ~(ALIGN - 1)

    os.makedirs(os.path.dirname(os.path.abspath(out_dat_path)), exist_ok=True)
    with open(orig_dat_path, "rb") as fin, open(out_dat_path, "wb") as fout:
        fout.write(b"\x00" * data_start)
        new_entries: List[Entry] = []
        cur_off = data_start

        for entry in entries:
            if entry.name in replacements:
                blob = replacements[entry.name]
            else:
                fin.seek(entry.offset)
                blob = fin.read(entry.size)

            fout.seek(cur_off)
            fout.write(blob)
            new_entries.append(Entry(name=entry.name, size=len(blob), offset=cur_off))
            cur_off = (cur_off + len(blob) + ALIGN - 1) & ~(ALIGN - 1)

        # Pad final size to 2048-byte boundary
        if cur_off > fout.tell():
            fout.seek(cur_off - 1)
            fout.write(b"\x00")

        fout.seek(0)
        fout.write(struct.pack("<8sII", MAGIC, len(new_entries), 0))
        for entry in new_entries:
            name_bytes = entry.name.encode("ascii")[:24].ljust(24, b"\x00")
            fout.write(struct.pack("<24sII", name_bytes, entry.size, entry.offset))
