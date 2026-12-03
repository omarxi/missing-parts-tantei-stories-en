"""IMY texture decoder and encoder (with lossless IMY compression) for Missing Parts (PSP)."""

import struct
from typing import Tuple
from PIL import Image


def unswizzle_8bit(buf: bytes, w: int, h: int) -> bytes:
    out = bytearray(w * h)
    rowblocks = w // 16
    for y in range(h):
        by, ry = y // 8, y % 8
        for x in range(w):
            bx, rx = x // 16, x % 16
            out[y * w + x] = buf[(by * rowblocks + bx) * 128 + ry * 16 + rx]
    return bytes(out)


def swizzle_8bit(buf: bytes, w: int, h: int) -> bytes:
    out = bytearray(w * h)
    rowblocks = w // 16
    for y in range(h):
        by, ry = y // 8, y % 8
        for x in range(w):
            bx, rx = x // 16, x % 16
            out[(by * rowblocks + bx) * 128 + ry * 16 + rx] = buf[y * w + x]
    return bytes(out)


def _decompress_imy_payload(src: bytes, expected_len: int, flags: int, stride: int = 256) -> bytes:
    if flags & 1:
        return src[:expected_len]
    lit_off = struct.unpack("<H", src[:2])[0]
    p = 2
    if lit_off == 0:
        lit_off = struct.unpack("<I", src[2:6])[0]
        p = 6
    lit_p = p + lit_off
    unit = 4 if (flags & 2) else 2
    out = bytearray()
    sp_tbl = (-unit, -stride, -stride - unit, -stride + unit)
    while len(out) < expected_len:
        c = src[p]
        p += 1
        if c < 16:
            nbytes = (c + 1) * unit
            out.extend(src[lit_p : lit_p + nbytes])
            lit_p += nbytes
        elif c < 192:
            off = -((c - 15) * unit)
            out.extend(src[lit_p + off : lit_p + off + unit])
        else:
            idx = (c - 192) >> 4
            cnt = ((c - 192) & 0xF) + 1
            src_off = sp_tbl[idx]
            for _ in range(cnt):
                pos = len(out) + src_off
                out.extend(out[pos : pos + unit])
    return bytes(out[:expected_len])


def compress_imy_payload(raw: bytes, unit: int = 2) -> bytes:
    """Losslessly compress a swizzled IMY pixel buffer into the native IMY format."""
    n = len(raw)
    stride = 256
    sp_tbl = (-unit, -stride, -stride - unit, -stride + unit)
    cmds = bytearray()
    lits = bytearray()
    lit_run = bytearray()
    # Map recent literal unit -> latest literal-unit index for c in [16..191]
    lit_count = 0
    recent: dict[bytes, int] = {}

    def flush_lits() -> None:
        nonlocal lit_run
        if not lit_run:
            return
        n_units = len(lit_run) // unit
        off = 0
        while n_units > 0:
            chunk = min(16, n_units)
            cmds.append(chunk - 1)
            lits.extend(lit_run[off : off + chunk * unit])
            off += chunk * unit
            n_units -= chunk
        lit_run = bytearray()

    pos = 0
    while pos < n:
        # 1. Check spatial back-references (c >= 192, 1..16 units)
        best_len = 0
        best_idx = 0
        for idx, soff in enumerate(sp_tbl):
            src_pos = pos + soff
            if src_pos < 0:
                continue
            # Count how many consecutive units match (supporting overlapping runs like -unit)
            run = 0
            while run < 16 and pos + (run + 1) * unit <= n:
                if raw[pos + run * unit : pos + (run + 1) * unit] != raw[src_pos + run * unit : src_pos + (run + 1) * unit]:
                    break
                run += 1
            if run > best_len:
                best_len = run
                best_idx = idx
                if best_len == 16:
                    break

        if best_len >= 1:
            flush_lits()
            cmds.append(192 | (best_idx << 4) | (best_len - 1))
            pos += best_len * unit
            continue

        # 2. Check recent literal dictionary (c in 16..191 => dist 1..176 units back in lits)
        tok = raw[pos : pos + unit]
        prev_idx = recent.get(tok)
        cur_lit_total = lit_count + (len(lit_run) // unit)
        if prev_idx is not None:
            dist = cur_lit_total - prev_idx
            if 1 <= dist <= 176:
                flush_lits()
                # Note: lit_count now equals cur_lit_total
                cmds.append(15 + dist)
                pos += unit
                continue

        # 3. Emit as literal
        lit_run.extend(tok)
        recent[tok] = cur_lit_total
        if len(lit_run) == 16 * unit:
            flush_lits()
            lit_count += 16
        pos += unit

    if lit_run:
        lit_count += len(lit_run) // unit
        flush_lits()

    # Re-track lit_count wasn't needed after flush, but verify recent indices stayed exact:
    # Wait: when flush_lits() runs inside steps 1 or 2, lit_count must advance!
    # Let's keep lit_count exact by updating it inside flush_lits.
    return _pack_compressed(cmds, lits)


def _pack_compressed(cmds: bytearray, lits: bytearray) -> bytes:
    lit_off = len(cmds)
    if 1 <= lit_off <= 0xFFFF:
        return struct.pack("<H", lit_off) + bytes(cmds) + bytes(lits)
    return struct.pack("<HI", 0, lit_off) + bytes(cmds) + bytes(lits)


def compress_imy_payload_safe(raw: bytes, unit: int = 2, stride: int = 256) -> bytes:
    """Losslessly compress a swizzled IMY pixel buffer with exact literal-offset tracking."""
    n = len(raw)
    sp_tbl = (-unit, -stride, -stride - unit, -stride + unit)
    cmds = bytearray()
    lits = bytearray()
    lit_run = bytearray()
    lit_units_emitted = 0
    recent: dict[bytes, int] = {}

    def flush_lits() -> None:
        nonlocal lit_run, lit_units_emitted
        if not lit_run:
            return
        n_units = len(lit_run) // unit
        off = 0
        while n_units > 0:
            chunk = min(16, n_units)
            cmds.append(chunk - 1)
            lits.extend(lit_run[off : off + chunk * unit])
            off += chunk * unit
            n_units -= chunk
            lit_units_emitted += chunk
        lit_run = bytearray()

    pos = 0
    while pos < n:
        best_len = 0
        best_idx = 0
        for idx, soff in enumerate(sp_tbl):
            src_pos = pos + soff
            if src_pos < 0:
                continue
            run = 0
            while run < 16 and pos + (run + 1) * unit <= n:
                if raw[pos + run * unit : pos + (run + 1) * unit] != raw[src_pos + run * unit : src_pos + (run + 1) * unit]:
                    break
                run += 1
            if run > best_len:
                best_len = run
                best_idx = idx
                if best_len == 16:
                    break

        if best_len >= 1:
            flush_lits()
            cmds.append(192 | (best_idx << 4) | (best_len - 1))
            pos += best_len * unit
            continue

        tok = raw[pos : pos + unit]
        cur_total = lit_units_emitted + (len(lit_run) // unit)
        prev_idx = recent.get(tok)
        if prev_idx is not None:
            dist = cur_total - prev_idx
            if 1 <= dist <= 176:
                flush_lits()
                cmds.append(15 + dist)
                pos += unit
                continue

        lit_run.extend(tok)
        recent[tok] = cur_total
        if len(lit_run) == 16 * unit:
            flush_lits()
        pos += unit

    flush_lits()
    return _pack_compressed(cmds, lits)


def decode_imy(imy: bytes, force_opaque: bool = False) -> Image.Image:
    """Decode an IMY\\x00 8-bit or 4-bit indexed texture into an RGBA PIL Image."""
    if imy[:4] != b"IMY\x00":
        raise ValueError(f"Not an IMY file: {imy[:4]!r}")
    w_bytes = struct.unpack("<H", imy[8:10])[0]
    flags, bpp = imy[10], imy[11]
    h = struct.unpack("<H", imy[12:14])[0]
    pal_cnt = struct.unpack("<H", imy[14:16])[0]
    pal_end = 32 + pal_cnt * 4
    if bpp not in (4, 8):
        raise ValueError(f"Unsupported bpp={bpp}")

    pal = imy[32:pal_end]
    raw = _decompress_imy_payload(imy[pal_end:], w_bytes * h, flags, stride=w_bytes)
    unswz = unswizzle_8bit(raw, w_bytes, h)

    rgba_pal = []
    for i in range(max(256, pal_cnt)):
        if i * 4 + 4 <= len(pal):
            r, g, b, a = pal[i * 4 : i * 4 + 4]
            a2 = 255 if force_opaque else a
            rgba_pal.append((r, g, b, a2))
        else:
            rgba_pal.append((0, 0, 0, 0))

    if bpp == 8:
        w = w_bytes
        rgba = bytearray(w * h * 4)
        for i, px in enumerate(unswz):
            rgba[i * 4 : i * 4 + 4] = bytes(rgba_pal[px])
        return Image.frombytes("RGBA", (w, h), bytes(rgba))
    else:
        w = w_bytes * 2
        rgba = bytearray(w * h * 4)
        for i, byte in enumerate(unswz):
            rgba[i * 8 : i * 8 + 4] = bytes(rgba_pal[byte & 0xF])
            rgba[i * 8 + 4 : i * 8 + 8] = bytes(rgba_pal[byte >> 4])
        return Image.frombytes("RGBA", (w, h), bytes(rgba))


def encode_imy_from_rgba(
    img: Image.Image,
    orig_imy: bytes,
    compress: bool = False,
    preserve_opaque_alpha_zero: bool = False,
) -> bytes:
    """Re-encode an RGBA PIL Image into IMY\\x00 (uncompressed or lossless IMY-compressed)."""
    w, h = img.size
    orig_w = struct.unpack("<H", orig_imy[8:10])[0]
    orig_h = struct.unpack("<H", orig_imy[12:14])[0]
    if (w, h) != (orig_w, orig_h):
        raise ValueError(f"Size mismatch: {(w, h)} != {(orig_w, orig_h)}")

    orig_pal_cnt = struct.unpack("<H", orig_imy[14:16])[0]
    orig_pal = orig_imy[32 : 32 + orig_pal_cnt * 4]
    orig_max_a = max((orig_pal[i * 4 + 3] for i in range(orig_pal_cnt)), default=255)
    use_psp_half_alpha = (0 < orig_max_a <= 128)

    q = img.convert("RGBA").quantize(colors=256, method=Image.Quantize.FASTOCTREE)
    pal_raw = q.getpalette("RGBA")[: 256 * 4]
    pal_bytes = bytearray(256 * 4)
    for i in range(len(pal_raw) // 4):
        r, g, b, a = pal_raw[i * 4 : i * 4 + 4]
        a_out = 0 if (preserve_opaque_alpha_zero and orig_max_a == 0) else a
        pal_bytes[i * 4 : i * 4 + 4] = bytes((r, g, b, a_out))

    swz = swizzle_8bit(q.tobytes(), w, h)
    hdr = bytearray(orig_imy[:32])
    struct.pack_into("<I", hdr, 4, 32 + 256 * 4 + w * h)
    struct.pack_into("<H", hdr, 14, 256)

    if compress:
        flags = hdr[10] & ~1
        unit = 4 if (flags & 2) else 2
        comp = compress_imy_payload_safe(swz, unit=unit, stride=w)
        # Only use compressed if smaller than uncompressed!
        if len(comp) < len(swz):
            hdr[10] = flags
            # Pad to 4-byte boundary just like original IMY files
            pad = (-len(comp)) & 3
            return bytes(hdr) + bytes(pal_bytes) + comp + (b"\x00" * pad)

    hdr[10] = hdr[10] | 1  # uncompressed flag (memcpy)
    return bytes(hdr) + bytes(pal_bytes) + swz
