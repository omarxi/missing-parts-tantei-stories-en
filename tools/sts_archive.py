"""Reader and writer for STS*.DAT / S_DEF.DAT sub-archives."""

import struct
from typing import List, Tuple

KEY = 0x7F


def _decode_bytes(data: bytes) -> bytes:
    return bytes((b - KEY) & 0xFF for b in data)


def _encode_bytes(data: bytes) -> bytes:
    return bytes((b + KEY) & 0xFF for b in data)


def unpack_sts(data: bytes) -> List[Tuple[str, bytes]]:
    """Unpack an STS*.DAT container into [(filename, bytes), ...]."""
    count, unk = struct.unpack("<II", data[:8])
    if unk != 0:
        raise ValueError(f"Unexpected STS header unk={unk}")

    table_start = 0x14
    entries = []
    for i in range(count):
        rec = _decode_bytes(data[table_start + i * 20 : table_start + (i + 1) * 20])
        off = struct.unpack("<I", rec[:4])[0]
        name = rec[4:].split(b"\x00", 1)[0].decode("ascii")
        entries.append((name, off))

    result: List[Tuple[str, bytes]] = []
    for i, (name, off) in enumerate(entries):
        end = entries[i + 1][1] if i + 1 < len(entries) else len(data)
        result.append((name, data[off:end]))
    return result


def pack_sts(items: List[Tuple[str, bytes]]) -> bytes:
    """Pack [(filename, bytes), ...] back into an STS*.DAT container."""
    count = len(items)
    header_pad = _encode_bytes(b"\x00" * 12)
    table_size = count * 20
    cur_off = 0x14 + table_size

    table = bytearray()
    body = bytearray()
    for name, blob in items:
        name_bytes = name.encode("ascii")[:16].ljust(16, b"\x00")
        rec = struct.pack("<I", cur_off) + name_bytes
        table.extend(_encode_bytes(rec))
        body.extend(blob)
        cur_off += len(blob)

    return struct.pack("<II", count, 0) + header_pad + bytes(table) + bytes(body)
