"""Render English menu graphics for TITLE2B.IMY, TITLE3B.IMY, and SYS01.IMY."""

import os
import struct
import sys
from typing import Dict, List, Tuple
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imy

FONT_PATH = "/usr/share/fonts/google-droid-sans-fonts/DroidSans-Bold.ttf"

# Exact pixel y-bands (y_start, y_end_inclusive, english_label) measured from TRUE 256x512 TITLE2B.IMY.
# Pitch is 24px per item (full 15-18px tall crisp labels).
TITLE_ITEMS: List[Tuple[int, int, str]] = [
    (5, 19, "Continue"),
    (29, 44, "Ep. 1: Silent Music Box"),
    (53, 68, "Ep. 2: Red Cameo"),
    (77, 92, "Ep. 3: Entrusted Paper Knife"),
    (100, 116, "Ep. 4: Scarred Teddy Bear"),
    (125, 140, "Ep. 5: Lost Pocket Watch"),
    (148, 164, "Ep. 6: Memory Pendant"),
    (173, 190, "Extra: Nothing Parts"),
    (197, 212, "Extra: Extra Parts"),
    (221, 236, "Case Files"),
    (244, 259, "Jukebox"),
    (269, 283, "Install"),
    (293, 308, "Extras"),
    (317, 331, "Story"),
]


def _draw_outlined_text(
    draw: ImageDraw.ImageDraw,
    xy: Tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: Tuple[int, int, int, int],
    outline: Tuple[int, int, int, int],
) -> None:
    x, y = xy
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx != 0 or dy != 0:
                draw.text((x + dx, y + dy), text, font=font, fill=outline)
    draw.text((x, y), text, font=font, fill=fill)


def patch_title_imy(orig_bytes: bytes, is_glow: bool = False) -> bytes:
    """Render all 14 title menu items on the true 256x512 TITLE2B/TITLE3B texture."""
    img = imy.decode_imy(orig_bytes)
    w, h = img.size
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(FONT_PATH, 13)

    fill = (255, 255, 255, 255)
    outline = (20, 20, 20, 255)

    for y0, y1, label in TITLE_ITEMS:
        band_h = y1 - y0 + 1
        # Auto-fit long episode titles inside 248px width
        f = font
        bbox = draw.textbbox((0, 0), label, font=f)
        if bbox[2] - bbox[0] > 242:
            f = ImageFont.truetype(FONT_PATH, 12)
            bbox = draw.textbbox((0, 0), label, font=f)
        th = bbox[3] - bbox[1]
        ty = y0 + (band_h - th) // 2 - bbox[1]
        if is_glow:
            draw.text((6, ty), label, font=f, fill=(255, 255, 255, 190))
        else:
            _draw_outlined_text(draw, (6, ty), label, f, fill, outline)

    if is_glow:
        canvas = canvas.filter(ImageFilter.GaussianBlur(radius=2.0))

    return imy.encode_imy_from_rgba(canvas, orig_bytes)


def patch_btoexit_imy(orig_bytes: bytes) -> bytes:
    """Replace the 9 animation frames of 既読 in BTOEXIT.IMY with English SKIP."""
    img = imy.decode_imy(orig_bytes)
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT_PATH, 11)
    fill = (240, 135, 145, 255)
    outline = (15, 10, 15, 255)

    for y0 in (91, 119, 147):
        for x0 in (27, 93, 157):
            draw.rectangle([x0, y0, x0 + 36, y0 + 18], fill=(0, 0, 0, 0))
            _draw_outlined_text(draw, (x0 + 4, y0 + 2), "SKIP", font, fill, outline)

    return imy.encode_imy_from_rgba(img, orig_bytes)


def patch_mail3_imy(orig_bytes: bytes) -> bytes:
    """Replace 受信メール一覧 / 送信メール一覧 in MAIL3.IMY with Inbox / Sent Mail."""
    img = imy.decode_imy(orig_bytes)
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT_PATH, 10)
    blue = (10, 52, 165, 255)

    draw.rectangle([26, 2, 147, 14], fill=(0, 0, 0, 0))
    draw.text((34, 2), "Inbox", font=font, fill=blue)
    draw.text((90, 2), "Sent Mail", font=font, fill=blue)

    return imy.encode_imy_from_rgba(img, orig_bytes)


def patch_sys03_mpb(orig_bytes: bytes) -> bytes:
    """Translate the System / Settings screen overlay (SYS03.MPB: MAP header + 256x512 IMY tile atlas)."""
    imy_off = struct.unpack_from("<I", orig_bytes, 4)[0]
    cols, rows, tw, th = struct.unpack_from("<4H", orig_bytes, 16)
    tmap = [struct.unpack_from("<H", orig_bytes, 32 + 2 * i)[0] for i in range(cols * rows)]
    orig_imy = orig_bytes[imy_off:]
    atlas = imy.decode_imy(orig_imy)

    # Assemble full 480x288 screen canvas from 1-based tile indices
    screen = Image.new("RGBA", (cols * tw, rows * th), (0, 0, 0, 0))
    for r in range(rows):
        for c in range(cols):
            tid = tmap[r * cols + c]
            if tid == 0:
                continue
            slot = tid - 1
            tx, ty = (slot % 8) * tw, (slot // 8) * th
            screen.paste(atlas.crop((tx, ty, tx + tw, ty + th)), (c * tw, r * th))

    draw = ImageDraw.Draw(screen)
    # Use clean regular/sans font to match original crisp white anti-aliased UI style
    reg_font_path = "/usr/share/fonts/google-droid-sans-fonts/DroidSans.ttf"
    if not os.path.exists(reg_font_path):
        reg_font_path = FONT_PATH
    font_hdr = ImageFont.truetype(FONT_PATH, 15)
    font_lbl = ImageFont.truetype(reg_font_path, 14)
    font_btn = ImageFont.truetype(reg_font_path, 13)
    font_sm = ImageFont.truetype(FONT_PATH, 9)

    white = (240, 240, 245, 255)
    hdr_col = (168, 178, 242, 255)

    # Clear Japanese text regions while preserving borders, sliders, and 1..5 numbers
    draw.rectangle([208, 0, 278, 16], fill=(0, 0, 0, 0))      # Header システム
    draw.rectangle([86, 24, 236, 90], fill=(0, 0, 0, 0))      # Save/Load/Delete rows
    draw.rectangle([86, 94, 210, 182], fill=(0, 0, 0, 0))     # Panel / Text Speed / SE / BGM labels
    draw.rectangle([212, 114, 238, 138], fill=(0, 0, 0, 0))   # 遅 SLOW
    draw.rectangle([383, 114, 408, 138], fill=(0, 0, 0, 0))   # 速 FAST
    draw.rectangle([86, 186, 252, 252], fill=(0, 0, 0, 0))    # Bottom 3 rows

    # Draw English header centered in top gap (x=208..278)
    hb = draw.textbbox((0, 0), "SYSTEM", font=font_hdr)
    draw.text((243 - (hb[2] - hb[0]) // 2, 1), "SYSTEM", font=font_hdr, fill=hdr_col)

    # Case File Save / Load / Delete (buttons aligned inside original red highlight boxes)
    draw.text((90, 26), "Case File", font=font_lbl, fill=white)
    draw.text((193, 27), "Save", font=font_btn, fill=white)

    draw.text((90, 49), "Case File", font=font_lbl, fill=white)
    draw.text((193, 50), "Load", font=font_btn, fill=white)

    draw.text((90, 72), "Case File", font=font_lbl, fill=white)
    draw.text((189, 73), "Erase", font=font_btn, fill=white)

    # Options rows
    draw.text((90, 96), "Panel", font=font_lbl, fill=white)
    draw.text((90, 119), "Text Speed", font=font_lbl, fill=white)
    draw.text((213, 122), "SLOW", font=font_sm, fill=white)
    draw.text((385, 122), "FAST", font=font_sm, fill=white)
    draw.text((90, 142), "SE Volume", font=font_lbl, fill=white)
    draw.text((90, 165), "BGM Volume", font=font_lbl, fill=white)

    # Bottom action rows
    draw.text((90, 188), "Reset Defaults", font=font_lbl, fill=white)
    draw.text((90, 211), "Return to Title", font=font_lbl, fill=white)
    draw.text((90, 234), "Return to Game", font=font_lbl, fill=white)

    # Slice unique modified tiles back into the 256x512 atlas (keep shared border tiles 18, 69 intact)
    new_atlas = atlas.copy()
    counts: Dict[int, int] = {}
    for tid in tmap:
        if tid:
            counts[tid] = counts.get(tid, 0) + 1
    for r in range(rows):
        for c in range(cols):
            tid = tmap[r * cols + c]
            if tid == 0 or counts.get(tid, 0) > 1:
                continue
            slot = tid - 1
            tx, ty = (slot % 8) * tw, (slot // 8) * th
            tile = screen.crop((c * tw, r * th, (c + 1) * tw, (r + 1) * th))
            new_atlas.paste(tile, (tx, ty))

    new_imy = imy.encode_imy_from_rgba(new_atlas, orig_imy)
    return orig_bytes[:imy_off] + new_imy


def _decompress_imy_raw(imy_bytes: bytes) -> bytes:
    pal_end = struct.unpack("<H", imy_bytes[4:6])[0]
    flags = imy_bytes[10]
    src = imy_bytes[pal_end:]
    if flags & 1:
        return src
    lit_off = struct.unpack("<H", src[:2])[0]
    p = 2
    if lit_off == 0:
        lit_off = struct.unpack("<I", src[2:6])[0]
        p = 6
    lit_p = p + lit_off
    unit = 4 if (flags & 2) else 2
    stride = 256
    sp = [-unit, -stride, -stride - unit, -stride + unit]
    out = bytearray()
    end_cmd = p + lit_off
    while p < end_cmd:
        c = src[p]
        p += 1
        if c < 16:
            n = (c + 1) * unit
            out.extend(src[lit_p : lit_p + n])
            lit_p += n
        elif c < 192:
            off = -((c - 15) * unit)
            out.extend(src[lit_p + off : lit_p + off + unit])
        else:
            idx = (c - 192) >> 4
            cnt = ((c - 192) & 15) + 1
            for _ in range(cnt):
                pos = len(out) + sp[idx]
                out.extend(out[pos : pos + unit])
    return bytes(out)


def _unswizzle_4bpp(buf: bytes, wbytes: int, h: int) -> bytes:
    out = bytearray(wbytes * h)
    rb = wbytes // 16
    for y in range(h):
        by, ry = divmod(y, 8)
        for x in range(wbytes):
            bx, rx = divmod(x, 16)
            out[y * wbytes + x] = buf[(by * rb + bx) * 128 + ry * 16 + rx]
    return bytes(out)


def _swizzle_4bpp(buf: bytes, wbytes: int, h: int) -> bytes:
    out = bytearray(wbytes * h)
    rb = wbytes // 16
    for y in range(h):
        by, ry = divmod(y, 8)
        for x in range(wbytes):
            bx, rx = divmod(x, 16)
            out[(by * rb + bx) * 128 + ry * 16 + rx] = buf[y * wbytes + x]
    return bytes(out)


CARLITO_FONT_PATH = "/usr/share/fonts/google-carlito-fonts/Carlito-Regular.ttf"


def _render_carlito_glyph(ch: str, font: ImageFont.FreeTypeFont, baseline_y: int = 12):
    """Render one ASCII glyph into a 16x16 4-bit alpha grid (0..15) left-aligned at x=1.

    Returns (grid_16x16_nibbles, exact_ink_width).
    """
    if ch == " ":
        return [[0] * 16 for _ in range(16)], 4

    tmp = Image.new("L", (24, 24), 0)
    dr = ImageDraw.Draw(tmp)
    dr.text((2, baseline_y), ch, font=font, fill=255, anchor="ls")
    px = tmp.load()

    # Quantize to 4-bit (0..15) with mild 0.82 gamma boost so white text pops crisply on PSP
    nib = [[0] * 24 for _ in range(24)]
    min_x, max_x = 24, -1
    for y in range(16):
        for x in range(24):
            raw = px[x, y]
            if raw > 0:
                val = int(round(((raw / 255.0) ** 0.82) * 15.0))
                val = max(0, min(15, val))
                nib[y][x] = val
                if val >= 2:
                    if x < min_x:
                        min_x = x
                    if x > max_x:
                        max_x = x

    if max_x == -1:
        return [[0] * 16 for _ in range(16)], 4

    ink_w = max_x - min_x + 1
    # Left-align to x=1 (1px left margin inside 16x16 cell prevents PSP bilinear bleed).
    dst_x0 = 1 if ink_w <= 14 else 0
    grid = [[0] * 16 for _ in range(16)]
    for y in range(16):
        for dx in range(ink_w):
            tx = dst_x0 + dx
            if 0 <= tx < 16:
                grid[y][tx] = nib[y][min_x + dx]

    adv_w = max(2, min(14, ink_w))
    if ch in ("-", "_", "~"):
        adv_w = max(adv_w, 5)
    elif ch in (".", ",", ":", ";", "'", "!", "|"):
        adv_w = max(adv_w, 2)
    return grid, adv_w


def _render_carlito_halfwidth(ch: str, font: ImageFont.FreeTypeFont, baseline_y: int = 12, max_w: int = 7):
    """Render one half-width ASCII glyph strictly within an 8px fixed-width slot (ink <= 7px).

    Preserves exact Carlito-14 baseline/cap-height while cleanly fitting wide letters (M, W, m, w)
    so fixed-width 8px menus (e.g. Move menu) never overlap adjacent characters.
    """
    tmp = Image.new("L", (24, 24), 0)
    dr = ImageDraw.Draw(tmp)
    dr.text((2, baseline_y), ch, font=font, fill=255, anchor="ls")
    px = tmp.load()

    min_x, max_x = 24, -1
    for y in range(16):
        for x in range(24):
            if px[x, y] >= 16:
                if x < min_x:
                    min_x = x
                if x > max_x:
                    max_x = x

    grid = [[0] * 16 for _ in range(16)]
    if max_x == -1:
        return grid

    ink_w = max_x - min_x + 1
    strip = tmp.crop((min_x, 0, max_x + 1, 16))
    if ink_w > max_w:
        strip = strip.resize((max_w, 16), Image.LANCZOS)
        ink_w = max_w

    spx = strip.load()
    dst_x0 = (8 - ink_w) // 2
    for y in range(16):
        for dx in range(ink_w):
            raw = spx[dx, y]
            if raw > 0:
                val = int(round(((raw / 255.0) ** 0.82) * 15.0))
                grid[y][dst_x0 + dx] = max(0, min(15, val))
    return grid


def build_carlito_vwf_table(eboot_bytes: bytes) -> bytes:
    """Build the 164-byte exact per-character VWF width table for 0x74700 in EBOOT.BIN.

    Layout:
      bytes  0..87  -> Shift-JIS 0x8140..0x8197 (88 entries)
      bytes 88..163 -> Shift-JIS 0x824F..0x829A (76 entries)
    """
    fpath = CARLITO_FONT_PATH if os.path.exists(CARLITO_FONT_PATH) else FONT_PATH
    font = ImageFont.truetype(fpath, 14)

    pat = struct.pack("<HHH", 0x8140, 0x8149, 0x8168)
    idx = eboot_bytes.find(pat)
    if idx == -1:
        raise ValueError("Could not locate ASCII->SJIS table in EBOOT.BIN")
    tbl_start = idx - 0x20 * 2

    # Default widths for non-ASCII Shift-JIS punctuation/symbols in 0x8140..0x8197
    vwf = bytearray([13] * 164)
    for sj, default_w in [(0x8145, 6), (0x8163, 13), (0x815C, 14), (0x8175, 8), (0x8176, 8), (0x8177, 8), (0x8178, 8)]:
        if 0x8140 <= sj <= 0x8197:
            vwf[sj - 0x8140] = default_w

    for code in range(0x20, 0x7F):
        ch = chr(code)
        sj = struct.unpack_from("<H", eboot_bytes, tbl_start + code * 2)[0]
        _, adv_w = _render_carlito_glyph(ch, font, baseline_y=12)
        if 0x8140 <= sj <= 0x8197:
            vwf[sj - 0x8140] = adv_w
        elif 0x824F <= sj <= 0x829A:
            vwf[88 + (sj - 0x824F)] = adv_w

    return bytes(vwf)


def patch_moji00_imy(orig_bytes: bytes, eboot_bytes: bytes, moji_inb_bytes: bytes) -> bytes:
    """Replace all 94 printable ASCII glyphs in 4bpp MOJI_00.IMY with crisp Carlito-14 proportional glyphs."""
    pal_end = 32 + struct.unpack("<H", orig_bytes[14:16])[0] * 4
    raw = _decompress_imy_raw(orig_bytes)[:131072]
    unswz = _unswizzle_4bpp(raw, 256, 512)

    px = bytearray(512 * 512)
    for i, v in enumerate(unswz):
        px[2 * i] = v & 0xF
        px[2 * i + 1] = v >> 4

    pat = struct.pack("<HHH", 0x8140, 0x8149, 0x8168)
    tbl_start = eboot_bytes.find(pat) - 0x20 * 2
    n = struct.unpack("<I", moji_inb_bytes[:4])[0]
    sj2i: Dict[int, int] = {}
    for i in range(n):
        code, idx = struct.unpack_from("<HH", moji_inb_bytes, 4 + 4 * i)
        sj2i.setdefault(code, idx)

    fpath = CARLITO_FONT_PATH if os.path.exists(CARLITO_FONT_PATH) else FONT_PATH
    font = ImageFont.truetype(fpath, 14)

    for code in range(0x21, 0x7F):
        ch = chr(code)
        grid, adv_w = _render_carlito_glyph(ch, font, baseline_y=12)
        # 1. Replace full-width ASCII slot (used by VWF dialogue/speaker/profile/mail renderer)
        sj = struct.unpack_from("<H", eboot_bytes, tbl_start + code * 2)[0]
        if sj in sj2i:
            gidx = sj2i[sj] - 33
            if 0 <= gidx < 1024:
                gx, gy = (gidx % 32) * 16, (gidx // 32) * 16
                for y in range(16):
                    row_off = (gy + y) * 512 + gx
                    for x in range(16):
                        px[row_off + x] = grid[y][x]
        # 2. Also replace half-width ASCII slot (gidx = code - 0x20, used by 8px fixed-width menus!)
        hw_grid = _render_carlito_halfwidth(ch, font, baseline_y=12, max_w=7)
        hw_gidx = code - 0x20
        gx, gy = (hw_gidx % 32) * 16, (hw_gidx // 32) * 16
        for y in range(16):
            row_off = (gy + y) * 512 + gx
            for x in range(16):
                px[row_off + x] = hw_grid[y][x]

    packed = bytearray(131072)
    for i in range(131072):
        packed[i] = (px[2 * i] & 0xF) | ((px[2 * i + 1] & 0xF) << 4)

    swz = _swizzle_4bpp(bytes(packed), 256, 512)
    hdr_and_pal = bytearray(orig_bytes[:pal_end])
    hdr_and_pal[10] = hdr_and_pal[10] | 1  # uncompressed flag
    return bytes(hdr_and_pal) + swz


def patch_sys01_imy(orig_bytes: bytes) -> bytes:
    img = imy.decode_imy(orig_bytes)
    draw = ImageDraw.Draw(img)
    font_cmd = ImageFont.truetype(FONT_PATH, 11)

    # Clear top 4 rows (y=0..67): 2 rows of 6 verbs + 2 rows of System/Profiles
    draw.rectangle([0, 0, 255, 67], fill=(0, 0, 0, 0))

    # Exact UV column starts measured from original SYS01.IMY:
    # (0..30), (36..66), (73..97), (104..131), (138..181), (188..214)
    verbs = [
        (1, "Move"),
        (37, "Talk"),
        (74, "Ask"),
        (105, "Look"),
        (139, "Check"),
        (189, "Use"),
    ]
    # Original SYS01.IMY uses white text for unselected (row 1/3) and black text for selected on white pill (row 2/4)
    for y_off, fill in [(1, (255, 255, 255, 255)), (18, (1, 1, 1, 255))]:
        for x_off, word in verbs:
            draw.text((x_off, y_off), word, font=font_cmd, fill=fill)

    # Row 3 & 4: System (0..54) / Profiles (61..145)
    for y_off, fill in [(35, (255, 255, 255, 255)), (52, (1, 1, 1, 255))]:
        draw.text((2, y_off), "System", font=font_cmd, fill=fill)
        draw.text((63, y_off), "Profiles", font=font_cmd, fill=fill)

    # Replace the split CHARACTER FILE / 人物ファイル header banner:
    # Left half sits at (0..96, 96..128), right half sits at (0..96, 128..160) (keeping cursor at x>=100 intact).
    banner = Image.new("RGBA", (192, 32), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(banner)
    cond_path = "/usr/share/fonts/google-noto/NotoSans-ExtraCondensedBlack.ttf"
    if not os.path.exists(cond_path):
        cond_path = FONT_PATH
    f_bg = ImageFont.truetype(cond_path, 19)
    f_fg = ImageFont.truetype(FONT_PATH, 21)
    # Subtle gray background label + metallic-blue white-outlined foreground title
    bdraw.text((2, 6), "CHARACTER FILE", font=f_bg, fill=(115, 115, 120, 210))
    _draw_outlined_text(bdraw, (74, 3), "PROFILES", f_fg, (16, 102, 196, 255), (248, 252, 255, 255))
    draw.rectangle([0, 96, 95, 127], fill=(0, 0, 0, 0))
    draw.rectangle([0, 128, 95, 159], fill=(0, 0, 0, 0))
    img.paste(banner.crop((0, 0, 96, 32)), (0, 96))
    img.paste(banner.crop((96, 0, 192, 32)), (0, 128))

    return imy.encode_imy_from_rgba(img, orig_bytes, compress=True)


if __name__ == "__main__":
    import pspfs

    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dat = os.path.join(base, "extracted/PSP_GAME/USRDIR/DATA.DAT")

    t2 = patch_title_imy(pspfs.read_file(dat, "TITLE2B.IMY"), is_glow=False)
    imy.decode_imy(t2).save(os.path.join(base, "extracted/preview_TITLE2B.png"))

    s1 = patch_sys01_imy(pspfs.read_file(dat, "SYS01.IMY"))
    imy.decode_imy(s1).save(os.path.join(base, "extracted/preview_SYS01.png"))
    print("Saved preview_TITLE2B.png and preview_SYS01.png")
