"""IMY texture decoder and encoder for Missing Parts (PSP)."""

import struct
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


def decode_imy(imy: bytes) -> Image.Image:
    """Decode an IMY\\x00 8-bit indexed texture into an RGBA PIL Image."""
    if imy[:4] != b"IMY\x00":
        raise ValueError(f"Not an IMY file: {imy[:4]!r}")
    pal_end = struct.unpack("<H", imy[4:6])[0]
    w = struct.unpack("<H", imy[8:10])[0]
    flags, bpp = imy[10], imy[11]
    h = struct.unpack("<H", imy[12:14])[0]
    if bpp != 8:
        raise ValueError(f"Unsupported bpp={bpp}")

    pal = imy[32:pal_end]
    src = imy[pal_end:]
    if flags & 1:
        raw = src[: w * h]
    else:
        lit_off = struct.unpack("<H", src[:2])[0]
        p = 2
        if lit_off == 0:
            lit_off = struct.unpack("<I", src[2:6])[0]
            p = 6
        lit_p = p + lit_off
        unit = 4 if (flags & 2) else 2
        stride = 256  # chunk stride used by IMY compressor
        out = bytearray()
        sp_tbl = [-unit, -stride, -stride - unit, -stride + unit]
        while len(out) < w * h:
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
        raw = bytes(out[: w * h])

    unswz = unswizzle_8bit(raw, w, h)
    rgba_pal = [
        tuple(pal[i * 4 : i * 4 + 4]) if i * 4 + 4 <= len(pal) else (0, 0, 0, 0)
        for i in range(256)
    ]
    rgba = bytearray(w * h * 4)
    for i, px in enumerate(unswz):
        r, g, b, a = rgba_pal[px]
        rgba[i * 4 : i * 4 + 4] = bytes((r, g, b, min(255, a * 2 if a <= 128 else a)))
    return Image.frombytes("RGBA", (w, h), bytes(rgba))


def encode_imy_from_rgba(img: Image.Image, orig_imy: bytes) -> bytes:
    """Re-encode an RGBA PIL Image into IMY\\x00 using an uncompressed swizzled payload (flags |= 1)."""
    w, h = img.size
    orig_w = struct.unpack("<H", orig_imy[8:10])[0]
    orig_h = struct.unpack("<H", orig_imy[12:14])[0]
    if (w, h) != (orig_w, orig_h):
        raise ValueError(f"Size mismatch: {(w, h)} != {(orig_w, orig_h)}")

    # Quantize to 256 RGBA colors cleanly
    q = img.convert("RGBA").quantize(colors=256, method=Image.Quantize.FASTOCTREE)
    pal_raw = q.getpalette("RGBA")[: 256 * 4]
    pal_bytes = bytearray(256 * 4)
    for i in range(len(pal_raw) // 4):
        r, g, b, a = pal_raw[i * 4 : i * 4 + 4]
        # PSP alpha is 0..128 (or 0..255; keep original 0..255 halved if >128? Let's check: orig palettes used 0..255)
        pal_bytes[i * 4 : i * 4 + 4] = bytes((r, g, b, a))

    swz = swizzle_8bit(q.tobytes(), w, h)
    hdr = bytearray(orig_imy[:32])
    hdr[10] = hdr[10] | 1  # uncompressed flag (memcpy)
    struct.pack_into("<H", hdr, 4, 32 + 256 * 4)
    return bytes(hdr) + bytes(pal_bytes) + swz
