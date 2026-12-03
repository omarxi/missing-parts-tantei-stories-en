"""MAP\\x00 and MAP\\x01 (.MPB) tilemap image decoder and re-encoder for Missing Parts (PSP)."""

import struct
from typing import Tuple
from PIL import Image

import imy


def parse_mpb_header(blob: bytes) -> Tuple[bytes, int, int, int, int, int, int, int, int, int]:
    """Return (magic, imy_off, cols, rows, tw, th, pw, ph, ox, oy)."""
    magic = blob[:4]
    if magic not in (b"MAP\x00", b"MAP\x01"):
        raise ValueError(f"Unexpected MPB magic: {magic!r}")
    imy_off = struct.unpack("<I", blob[4:8])[0]
    cols, rows, tw, th = struct.unpack("<4H", blob[16:24])
    is_v1 = (magic == b"MAP\x01")
    pw = tw + 2 if (is_v1 and (tw % 16) != 0) else tw
    ph = th + 2 if (is_v1 and (th % 16) != 0) else th
    ox = 1 if pw != tw else 0
    oy = 1 if ph != th else 0
    return magic, imy_off, cols, rows, tw, th, pw, ph, ox, oy


def _imy_is_all_zero_alpha(imy_blob: bytes) -> bool:
    pal_cnt = struct.unpack("<H", imy_blob[14:16])[0]
    pal = imy_blob[32 : 32 + pal_cnt * 4]
    return all(pal[i * 4 + 3] == 0 for i in range(pal_cnt))


def decode_mpb(blob: bytes) -> Image.Image:
    """Decode a MAP\\x00 or MAP\\x01 .MPB file into a full-size RGBA PIL Image."""
    magic, imy_off, cols, rows, tw, th, pw, ph, ox, oy = parse_mpb_header(blob)
    all_zero_a = _imy_is_all_zero_alpha(blob[imy_off:])
    atlas = imy.decode_imy(blob[imy_off:], force_opaque=all_zero_a)
    tiles_per_row = atlas.width // pw
    canvas = Image.new("RGBA", (cols * tw, rows * th), (0, 0, 0, 0))
    tmap = blob[32:imy_off]
    for r in range(rows):
        for c in range(cols):
            idx_pos = (r * cols + c) * 2
            if idx_pos + 2 > len(tmap):
                continue
            tid = struct.unpack("<H", tmap[idx_pos : idx_pos + 2])[0]
            tid_num = tid & 0x7FFF
            if tid_num == 0:
                continue
            slot = tid_num - 1
            tx = (slot % tiles_per_row) * pw + ox
            ty = (slot // tiles_per_row) * ph + oy
            if ty + th <= atlas.height and tx + tw <= atlas.width:
                tile = atlas.crop((tx, ty, tx + tw, ty + th))
                canvas.paste(tile, (c * tw, r * th))
    return canvas


def encode_mpb(canvas: Image.Image, orig_blob: bytes, compress: bool = True) -> bytes:
    """Re-encode an edited RGBA canvas back into an MPB matching orig_blob's tile layout.

    Handles both MAP\\x00 (including deduplicated tilemaps by allocating unique slots if
    needed when canvas tiles differ) and MAP\\x01 (with 1px clamped edge borders).
    """
    magic, imy_off, cols, rows, tw, th, pw, ph, ox, oy = parse_mpb_header(orig_blob)
    expected_size = (cols * tw, rows * th)
    if canvas.size != expected_size:
        raise ValueError(f"Canvas size {canvas.size} != expected {expected_size}")
    canvas = canvas.convert("RGBA")

    orig_imy = orig_blob[imy_off:]
    atlas_w = struct.unpack("<H", orig_imy[8:10])[0]
    atlas_h = struct.unpack("<H", orig_imy[12:14])[0]
    tiles_per_row = atlas_w // pw
    max_slots = tiles_per_row * (atlas_h // ph)

    orig_tmap = bytearray(orig_blob[32:imy_off])
    # Collect tile flags and check if any non-empty tile needs a unique slot
    orig_atlas = imy.decode_imy(orig_imy, force_opaque=False)

    # Check whether original tilemap reuses slots across cells whose edited pixels now differ.
    # Build a clean tilemap + atlas:
    # - Keep identical tiles deduplicated by pixel bytes so we never exceed max_slots!
    # - Preserve opaque bit (0x8000) when tile is fully opaque (all alpha >= 250) and original had opaque tiles.
    has_any_opaque_flag = False
    for r in range(rows):
        for c in range(cols):
            idx_pos = (r * cols + c) * 2
            if idx_pos + 2 <= len(orig_tmap):
                if struct.unpack("<H", orig_tmap[idx_pos : idx_pos + 2])[0] & 0x8000:
                    has_any_opaque_flag = True
                    break

    # First check if writing directly into original unique slots works (fast path for MAP\x01 / 1:1 maps)
    slot_to_cells = {}
    for r in range(rows):
        for c in range(cols):
            idx_pos = (r * cols + c) * 2
            if idx_pos + 2 > len(orig_tmap):
                continue
            tid = struct.unpack("<H", orig_tmap[idx_pos : idx_pos + 2])[0]
            tid_num = tid & 0x7FFF
            if tid_num > 0:
                slot_to_cells.setdefault(tid_num - 1, []).append((r, c))

    def paste_tile_with_border(dst_atlas: Image.Image, tile_img: Image.Image, slot: int) -> None:
        bx = (slot % tiles_per_row) * pw
        by = (slot // tiles_per_row) * ph
        dst_atlas.paste(tile_img, (bx + ox, by + oy))
        if ox == 1 and oy == 1:
            # Clamp 1px edge border to avoid PSP bilinear bleed
            top = tile_img.crop((0, 0, tw, 1))
            bot = tile_img.crop((0, th - 1, tw, th))
            dst_atlas.paste(top, (bx + 1, by))
            dst_atlas.paste(bot, (bx + 1, by + ph - 1))
            # Left & right columns (including corners)
            strip_l = dst_atlas.crop((bx + 1, by, bx + 2, by + ph))
            strip_r = dst_atlas.crop((bx + pw - 2, by, bx + pw - 1, by + ph))
            dst_atlas.paste(strip_l, (bx, by))
            dst_atlas.paste(strip_r, (bx + pw - 1, by))

    # Build deduplicated tilemap from canvas
    new_tmap = bytearray(orig_tmap)
    new_atlas = Image.new("RGBA", (atlas_w, atlas_h), (0, 0, 0, 0))
    tile_cache = {}  # (bytes, opaque_flag) -> slot
    next_slot = 0

    for r in range(rows):
        for c in range(cols):
            idx_pos = (r * cols + c) * 2
            if idx_pos + 2 > len(new_tmap):
                continue
            orig_tid = struct.unpack("<H", orig_tmap[idx_pos : idx_pos + 2])[0]
            tile = canvas.crop((c * tw, r * th, (c + 1) * tw, (r + 1) * th))
            a_min, a_max = tile.getchannel("A").getextrema()
            if a_max == 0:
                struct.pack_into("<H", new_tmap, idx_pos, 0)
                continue
            # Preserve 0x8000 flag whenever original file uses 0x8000 tile flags
            use_high_bit = bool(orig_tid & 0x8000) or has_any_opaque_flag
            key = (tile.tobytes(), use_high_bit)
            slot = tile_cache.get(key)
            if slot is None:
                if next_slot >= max_slots:
                    # Grow atlas height by 64/128/256 (power-of-two/multiple of 64) if needed
                    new_h = atlas_h + max(ph, 64)
                    # Round up to multiple of 64 (or next power of 2 for PSP compatibility)
                    p2 = 64
                    while p2 < new_h:
                        p2 *= 2
                    grown = Image.new("RGBA", (atlas_w, p2), (0, 0, 0, 0))
                    grown.paste(new_atlas, (0, 0))
                    new_atlas = grown
                    atlas_h = p2
                    max_slots = tiles_per_row * (atlas_h // ph)
                slot = next_slot
                next_slot += 1
                tile_cache[key] = slot
                paste_tile_with_border(new_atlas, tile, slot)
            tid_val = (slot + 1) | (0x8000 if use_high_bit else 0)
            struct.pack_into("<H", new_tmap, idx_pos, tid_val)

    # Update orig_imy header if atlas_h grew
    imy_hdr_src = bytearray(orig_imy)
    if atlas_h != struct.unpack("<H", orig_imy[12:14])[0]:
        struct.pack_into("<H", imy_hdr_src, 12, atlas_h)
    new_imy = imy.encode_imy_from_rgba(
        new_atlas,
        bytes(imy_hdr_src),
        compress=compress,
        preserve_opaque_alpha_zero=_imy_is_all_zero_alpha(orig_imy),
    )

    # Update MPB header tile count field if present (byte 14..16 = num_tiles + 1? Keep header intact except if next_slot grew)
    mpb_hdr = bytearray(orig_blob[:32])
    orig_cnt = struct.unpack("<H", mpb_hdr[14:16])[0]
    if orig_cnt > 0 and next_slot + 1 > orig_cnt:
        struct.pack_into("<H", mpb_hdr, 14, next_slot + 1)

    return bytes(mpb_hdr) + bytes(new_tmap) + new_imy
