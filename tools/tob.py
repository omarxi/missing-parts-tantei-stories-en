"""Parser, extractor, and rebuilder for .tob and .mao script files."""

import struct
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

XOR_KEY = 0xDA

# Opcodes whose operands are (pool_offset >> 2) uint16 string pointers.
TRANSLATABLE_KINDS = {
    0x3B: "say",
    0x49: "choice",
    0x4C: "choice",
    0x4E: "choice",
    0x4F: "choice",
    0x50: "choice",
    0x7E: "title",
    0x84: "fmt",
}


def _string_arg_indices(n: int, op: int) -> List[int]:
    """Return operand indices (0-based after opcode) that are string pointers."""
    if op == 0x3B and n == 2:
        return [0]
    if op == 0x4C and n >= 2:
        return list(range(n - 1))
    if op in (0x4E, 0x4F, 0x50) and n >= 3:
        return list(range(1, n - 1))
    if op == 0x7E and n == 2:
        return [0]
    if op == 0x84 and n == 7:
        return [5]
    if op == 0x01 and n == 3:
        return [0]
    if op == 0x09 and n == 3:
        return [1]
    if op == 0x0C and n == 2:
        return [0]
    if op == 0x49 and n == 4:
        return [2]
    if op == 0x52 and n == 9:
        return [0]
    if op == 0x80 and n == 6:
        return [0]
    if op == 0x8C and n == 2:
        return [0]
    return []


@dataclass
class StringRef:
    ref_id: int
    pc: int
    arg_idx: int
    op: int
    kind: str
    word_off: int
    text: str


def _find_bytecode_start(data: bytes, txt_off: int) -> int:
    pos = 0x20
    while pos + 8 <= txt_off:
        if data[pos : pos + 8] == b"\x00" * 8:
            return pos + 8
        pos += 4
    raise ValueError("Could not find 8-byte zero terminator after 0x20 header table")


def _decode_pool(data: bytes, txt_off: int, pool_end: int) -> bytes:
    return bytes(b ^ XOR_KEY for b in data[txt_off:pool_end])


def _read_cstr(pool: bytes, byte_off: int) -> bytes:
    z = pool.find(b"\x00", byte_off)
    if z == -1:
        return pool[byte_off:]
    return pool[byte_off:z]


def extract_strings(data: bytes) -> List[StringRef]:
    """Extract all translatable string references in execution/bytecode order."""
    if len(data) < 32:
        return []

    hdr = struct.unpack("<8I", data[:32])
    txt_off = hdr[4]
    end_off = hdr[7]
    pool_end = end_off if end_off > 0 else len(data)
    pool = _decode_pool(data, txt_off, pool_end)

    pos = _find_bytecode_start(data, txt_off)
    refs: List[StringRef] = []
    ref_id = 0

    while pos < txt_off:
        n = data[pos]
        if n == 0 or pos + n * 2 > txt_off:
            break
        op = data[pos + 1]
        if op in TRANSLATABLE_KINDS:
            kind = TRANSLATABLE_KINDS[op]
            for arg_i in _string_arg_indices(n, op):
                w = struct.unpack("<H", data[pos + 2 + arg_i * 2 : pos + 4 + arg_i * 2])[0]
                raw = _read_cstr(pool, w * 4)
                text = raw.decode("shift_jis", errors="replace")
                refs.append(
                    StringRef(
                        ref_id=ref_id,
                        pc=pos,
                        arg_idx=arg_i,
                        op=op,
                        kind=kind,
                        word_off=w,
                        text=text,
                    )
                )
                ref_id += 1
        pos += n * 2

    return refs


def rebuild_tob(data: bytes, translations: Dict[int, str]) -> bytes:
    """Rebuild a .tob/.mao binary with translated strings keyed by ref_id."""
    if len(data) < 32 or not translations:
        return data

    hdr = list(struct.unpack("<8I", data[:32]))
    txt_off = hdr[4]
    meta_len = hdr[5]
    end_off = hdr[7]
    has_tail = end_off > 0
    pool_end = end_off if has_tail else len(data)
    pool = _decode_pool(data, txt_off, pool_end)
    tail = bytearray(data[pool_end:]) if has_tail else bytearray()

    # Parse all original 4-byte-aligned string slots in the pool after meta_len
    orig_words: List[Tuple[int, bytes]] = []
    pos = 4
    while pos < len(pool):
        z = pool.find(b"\x00", pos)
        if z == -1:
            orig_words.append((pos >> 2, pool[pos:]))
            break
        orig_words.append((pos >> 2, pool[pos:z]))
        pos = (z + 4) & ~3

    # Build new pool starting with exact original 4-byte size placeholder + meta_len bytes
    new_pool = bytearray(pool[:meta_len])
    old_word_to_new: Dict[int, int] = {}

    # Preserve meta strings (e.g. .\s1_d01.tob, s1_d01.sts, s1_d01_db) at their exact offsets
    for w, raw in orig_words:
        if w * 4 < meta_len:
            old_word_to_new[w] = w

    def append_str(raw_bytes: bytes) -> int:
        # 4-byte aligned offset
        while len(new_pool) % 4 != 0:
            new_pool.append(0)
        w_off = len(new_pool) >> 2
        new_pool.extend(raw_bytes)
        new_pool.append(0)
        while len(new_pool) % 4 != 0:
            new_pool.append(0)
        return w_off

    # Copy all original non-meta strings first so non-translatable & unedited strings keep order
    for w, raw in orig_words:
        if w * 4 >= meta_len:
            old_word_to_new[w] = append_str(raw)

    # Walk bytecode, remapping all string pointers and inserting translated overrides
    out_code = bytearray(data[:txt_off])
    pc = _find_bytecode_start(data, txt_off)
    ref_id = 0

    while pc < txt_off:
        n = out_code[pc]
        if n == 0 or pc + n * 2 > txt_off:
            break
        op = out_code[pc + 1]
        is_trans = op in TRANSLATABLE_KINDS
        for arg_i in _string_arg_indices(n, op):
            off_pos = pc + 2 + arg_i * 2
            old_w = struct.unpack("<H", out_code[off_pos : off_pos + 2])[0]
            if is_trans and ref_id in translations:
                new_raw = translations[ref_id].encode("shift_jis", errors="replace")
                new_w = append_str(new_raw)
            else:
                new_w = old_word_to_new.get(old_w, old_w)
            if new_w >= 0x10000:
                raise ValueError(f"String pool overflow (>256KB) at pc=0x{pc:x}")
            struct.pack_into("<H", out_code, off_pos, new_w)
            if is_trans:
                ref_id += 1
        pc += n * 2

    # Update pool length at pool[0:4]
    struct.pack_into("<I", new_pool, 0, len(new_pool))

    # Remap tail table string word offsets if present
    if has_tail:
        for i in range(0, len(tail) - 3, 4):
            w_val, code_val = struct.unpack("<HH", tail[i : i + 4])
            if w_val != 0 and w_val in old_word_to_new:
                struct.pack_into("<H", tail, i, old_word_to_new[w_val])

    new_pool_end = txt_off + len(new_pool)
    if has_tail:
        size_diff = new_pool_end - end_off
        hdr[1] = hdr[1] + size_diff
        hdr[7] = new_pool_end
    else:
        hdr[1] = new_pool_end + 4

    struct.pack_into("<8I", out_code, 0, *hdr)
    enc_pool = bytes(b ^ XOR_KEY for b in new_pool)
    return bytes(out_code) + enc_pool + bytes(tail)
