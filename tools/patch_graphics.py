"""Comprehensive UI, Title Card, Jukebox, Credits, Report, Case Note, and Prop graphic patcher."""

import os
import struct
from typing import Dict, List, Tuple
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import imy
import mpb
import pspfs

# Font paths (with fallbacks)
def _pick_font(*candidates: str) -> str:
    for p in candidates:
        if os.path.exists(p):
            return p
    return "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"


FONT_SANS = _pick_font(
    "/usr/share/fonts/google-noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Regular.ttf",
    "/usr/share/fonts/google-droid-sans-fonts/DroidSans.ttf",
)
FONT_SANS_BOLD = _pick_font(
    "/usr/share/fonts/google-noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Bold.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
)
FONT_SANS_COND = _pick_font(
    "/usr/share/fonts/google-noto/NotoSans-CondensedSemiBold.ttf",
    "/usr/share/fonts/google-noto/NotoSans-ExtraCondensed.ttf",
    FONT_SANS,
)
FONT_SERIF = _pick_font(
    "/usr/share/fonts/google-crosextra-caladea-fonts/Caladea-Regular.ttf",
    "/usr/share/fonts/google-noto/NotoSerif-Regular.ttf",
    FONT_SANS,
)
FONT_SERIF_BOLD = _pick_font(
    "/usr/share/fonts/google-crosextra-caladea-fonts/Caladea-Bold.ttf",
    FONT_SANS_BOLD,
)
FONT_SERIF_ITALIC = _pick_font(
    "/usr/share/fonts/google-crosextra-caladea-fonts/Caladea-BoldItalic.ttf",
    "/usr/share/fonts/liberation-sans-fonts/LiberationSans-BoldItalic.ttf",
    FONT_SANS_BOLD,
)


def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    words = text.split()
    lines: List[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        bb = draw.textbbox((0, 0), cand, font=font)
        if bb[2] - bb[0] <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _draw_centered(draw: ImageDraw.ImageDraw, cx: int, y: int, text: str, font: ImageFont.FreeTypeFont, fill) -> int:
    bb = draw.textbbox((0, 0), text, font=font)
    w = bb[2] - bb[0]
    draw.text((cx - w // 2, y), text, font=font, fill=fill)
    return bb[3] - bb[1]


def _draw_outlined(
    draw: ImageDraw.ImageDraw,
    xy: Tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill,
    outline,
    radius: int = 1,
) -> None:
    x, y = xy
    for dx in range(-radius, radius + 1):
        for dy in range(-radius, radius + 1):
            if dx or dy:
                draw.text((x + dx, y + dy), text, font=font, fill=outline)
    draw.text((x, y), text, font=font, fill=fill)


# ---------------------------------------------------------------------------
# 1. Core UI & System Screens
# ---------------------------------------------------------------------------

def patch_ocg_pt_imy(orig: bytes) -> bytes:
    """Replace 未整理 stamp in top-right of OCG_PT.IMY with Unfiled."""
    img = imy.decode_imy(orig)
    # Sample clean paper background from top-right card (204..252, 4..10)
    paper = img.crop((204, 4, 252, 12))
    for y in range(12, 38, 8):
        img.paste(paper, (204, y))
    draw = ImageDraw.Draw(img)
    f = _font(FONT_SERIF, 13)
    _draw_centered(draw, 228, 15, "Unfiled", f, (120, 118, 114, 255))
    return imy.encode_imy_from_rgba(img, orig, compress=True)


def patch_ocg_bg_mpb(orig: bytes) -> bytes:
    """Translate CG Gallery notebook button hints in OCG_BG.MPB."""
    img = mpb.decode_mpb(orig)
    draw = ImageDraw.Draw(img)
    f = _font(FONT_SANS, 11)
    gray = (108, 112, 118, 255)
    paper_l = img.getpixel((110, 60))
    paper_r = img.getpixel((330, 60))
    paper_br = img.getpixel((330, 230))

    # Top-left: [L] 前へ  [R] 次へ
    draw.rectangle([107, 25, 132, 42], fill=paper_l)
    draw.text((108, 27), "Prev", font=f, fill=gray)
    draw.rectangle([158, 25, 190, 42], fill=paper_l)
    draw.text((159, 27), "Next", font=f, fill=gray)

    # Top-right: [□] 前話  [△] 次話
    draw.rectangle([321, 25, 350, 42], fill=paper_r)
    draw.text((322, 27), "Prev", font=f, fill=gray)
    draw.rectangle([367, 25, 395, 42], fill=paper_r)
    draw.text((368, 27), "Next", font=f, fill=gray)

    # Bottom-right: [○] 決定  [×] キャンセル・終了
    draw.rectangle([268, 226, 297, 243], fill=paper_br)
    draw.text((269, 228), "Open", font=f, fill=gray)
    draw.rectangle([313, 226, 396, 243], fill=paper_br)
    draw.text((314, 228), "Cancel / Exit", font=f, fill=gray)

    return mpb.encode_mpb(img, orig, compress=True)


def patch_attent_mpb(orig: bytes) -> bytes:
    """Translate boot fiction disclaimer screen ATTENT.MPB with matching soft glow."""
    img = mpb.decode_mpb(orig)
    canvas = Image.new("RGBA", img.size, (0, 0, 0, 255))
    glow_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    text_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))

    f1 = _font(FONT_SANS, 16)
    f2 = _font(FONT_SANS, 14)
    lines = [
        (96, "This story is a work of fiction.", f1),
        (134, "Any resemblance to actual persons, companies,", f2),
        (156, "or organizations is purely coincidental.", f2),
    ]
    gdraw = ImageDraw.Draw(glow_layer)
    tdraw = ImageDraw.Draw(text_layer)
    cx = 240  # PSP 480px visible center
    for y, txt, f in lines:
        _draw_centered(gdraw, cx, y, txt, f, (255, 220, 195, 210))
        _draw_centered(tdraw, cx, y, txt, f, (245, 242, 238, 255))

    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=4.5))
    canvas.alpha_composite(glow_layer)
    canvas.alpha_composite(text_layer)
    return mpb.encode_mpb(canvas, orig, compress=True)


def patch_mail_bg_mpb(orig: bytes) -> bytes:
    """Replace 戻る on the Back button in MAIL1/2/4/5.MPB with Back."""
    img = mpb.decode_mpb(orig)
    draw = ImageDraw.Draw(img)
    bg_col = img.getpixel((110, 44))
    draw.rectangle([101, 42, 123, 54], fill=bg_col)
    f = _font(FONT_SANS_BOLD, 9)
    draw.text((101, 43), "Back", font=f, fill=(118, 120, 124, 255))
    return mpb.encode_mpb(img, orig, compress=True)


def patch_s6warning_mpb(orig: bytes) -> bytes:
    """Translate Episode 6 spoiler warning screen S6WARNING.MPB preserving WARNING art."""
    img = mpb.decode_mpb(orig)
    # Remove white Japanese text pixels while preserving the dark red WARNING watermark behind them!
    px = img.load()
    w, h = img.size
    # Sample watermark color in the middle band (y=98..168) by looking at non-white pixels in same row/col
    for y in range(52, 222):
        for x in range(18, 344):
            r, g, b, a = px[x, y]
            # White/gray text has g > 12 and b > 12 (the dark red WARNING watermark has g < 10, b < 10)
            if g > 12 or b > 12:
                # Reconstruct dark-red watermark if neighbors have it, else pure black
                in_wm = False
                for dx in (-8, -4, 4, 8):
                    nx = x + dx
                    if 0 <= nx < w:
                        nr, ng, nb, _ = px[nx, y]
                        if nr > 30 and ng < 12 and nb < 12:
                            in_wm = True
                            break
                px[x, y] = (54, 4, 4, 255) if in_wm else (0, 0, 0, 255)

    draw = ImageDraw.Draw(img)
    cx = 180
    f_hdr = _font(FONT_SANS_BOLD, 14)
    f_body = _font(FONT_SANS, 12)
    white = (242, 242, 245, 255)
    _draw_centered(draw, cx, 60, "Attention, Detectives:", f_hdr, white)
    body = [
        (94, "Episode 6 references every case"),
        (112, "Kyosuke Makami has solved so far."),
        (144, "Because the full truths of Episodes 1-5"),
        (162, "are revealed in this story, please"),
        (180, "clear them first before playing."),
    ]
    for y, line in body:
        _draw_centered(draw, cx, y, line, f_body, white)

    return mpb.encode_mpb(img, orig, compress=True)


def patch_rankbase_mpb(orig: bytes) -> bytes:
    """Translate Detective Rank report card background RANKBASE.MPB."""
    img = mpb.decode_mpb(orig)
    # Paint rotated English text cleanly over the rotated Japanese labels on the paper!
    # First erase the Japanese text regions with paper-white / top-paper gray:
    draw = ImageDraw.Draw(img)
    # 1. Top receipt label 領収証 (x=82..166, y=42..56)
    rec_bg = img.getpixel((70, 48))
    draw.rectangle([82, 42, 166, 56], fill=rec_bg)
    draw.text((98, 43), "RECEIPT", font=_font(FONT_SERIF, 12), fill=(70, 70, 75, 255))

    # Helper to paste rotated text onto the ~11.5 degree tilted report sheet
    def paste_rot(text: str, font, fill, xy: Tuple[int, int], angle: float = 11.2, clear_wh: Tuple[int, int] = (0, 0), clear_col=(250, 250, 252, 255)):
        cw, ch = clear_wh
        if cw > 0 and ch > 0:
            patch = Image.new("RGBA", (cw, ch), clear_col)
            pdraw = ImageDraw.Draw(patch)
            pdraw.text((2, 2), text, font=font, fill=fill)
            rot = patch.rotate(angle, resample=Image.BICUBIC, expand=True)
            img.alpha_composite(rot, xy)

    # 2. Title 調査報告書 -> CASE REPORT (keep upper paperclip arc intact, wipe all kanji)
    clip_crop = img.crop((275, 55, 325, 130))
    paste_rot("CASE REPORT", _font(FONT_SANS_BOLD, 17), (35, 35, 38, 255), (186, 86), angle=11.0, clear_wh=(152, 34), clear_col=(251, 251, 253, 255))
    # Restore only the upper metal paperclip loop (y=55..88) above the text
    cpx = clip_crop.load()
    ipx = img.load()
    for cy in range(34):
        for cx_i in range(clip_crop.width):
            r, g, b, a = cpx[cx_i, cy]
            if r < 160 and g < 160 and b < 160:
                ipx[275 + cx_i, 55 + cy] = (r, g, b, a)

    # 3. 調査担当者 -> Investigator (left cell)
    paste_rot("Investigator", _font(FONT_SANS_BOLD, 11), (40, 40, 44, 255), (42, 204), angle=11.2, clear_wh=(70, 20), clear_col=(248, 248, 250, 255))

    # 4. 真神恭介 -> Kyosuke Makami (handwritten purple-blue ink!)
    paste_rot("Kyosuke Makami", _font(FONT_SERIF_ITALIC, 15), (96, 86, 128, 255), (128, 146), angle=11.2, clear_wh=(130, 24), clear_col=(250, 250, 252, 255))

    # 5. Bottom summary line & wipe trailing purple ink at bottom right
    paste_rot("Findings reported below.", _font(FONT_SANS, 10), (50, 50, 55, 255), (160, 224), angle=11.2, clear_wh=(205, 42), clear_col=(248, 248, 250, 255))
    paste_rot("Summary", _font(FONT_SANS, 9), (60, 60, 65, 255), (60, 256), angle=11.2, clear_wh=(60, 15), clear_col=(248, 248, 250, 255))

    return mpb.encode_mpb(img, orig, compress=True)


# ---------------------------------------------------------------------------
# 2. Episode Title Cards (TIT01/02 + TTL1..6 animated layers)
# ---------------------------------------------------------------------------

EPISODE_TITLES = {
    1: ("Silent", "Music Box", (235, 195, 55, 255), (242, 242, 245, 255)),
    2: ("Red", "Cameo", (208, 38, 52, 255), (242, 242, 245, 255)),
    3: ("Entrusted", "Paper Knife", (200, 175, 42, 255), (205, 34, 42, 255)),
    4: ("Scarred", "Teddy Bear", (215, 165, 38, 255), (205, 34, 42, 255)),
    5: ("Pocket Watch", "of Doubt", (200, 195, 205, 255), (235, 232, 238, 255)),
    6: ("Pendant", "of Memories", (195, 78, 175, 255), (195, 78, 175, 255)),
}


def patch_tit_mpb(orig: bytes, ep: int) -> bytes:
    """Translate TIT01.MPB / TIT02.MPB episode title cards (preserving transparent bg)."""
    img = mpb.decode_mpb(orig)
    draw = ImageDraw.Draw(img)
    # Keep "File:1" / "File:2" at y=70..104, clear Japanese title below y=108 cleanly to transparent
    draw.rectangle([0, 108, img.width, 165], fill=(0, 0, 0, 0))
    t1, t2, _, _ = EPISODE_TITLES[ep]
    title = f"{t1} {t2}"
    f = _font(FONT_SERIF_ITALIC, 24)
    _draw_centered(draw, 180, 114, title, f, (238, 238, 242, 127))
    return mpb.encode_mpb(img, orig, compress=True)


def patch_ttl_mpb(orig: bytes, ep: int, layer: str) -> bytes:
    """Translate animated Episode 1-6 title layers TTL{ep}{A1,A2,B1,B2,C}.MPB."""
    img = mpb.decode_mpb(orig)
    w, h = img.size
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    t1, t2, col1, col2 = EPISODE_TITLES[ep]
    cx = min(w, 360) // 2

    if layer == "A1":
        # Small first half of title (white/tinted)
        f = _font(FONT_SERIF_BOLD, 30)
        _draw_centered(draw, cx, 95, t1, f, (240, 240, 245, 255))
    elif layer == "A2":
        # Large dramatic zoom layer for first half
        f = _font(FONT_SERIF_BOLD, 54)
        _draw_centered(draw, w // 2, h // 2 - 36, t1, f, (230, 225, 235, 215))
    elif layer == "B1":
        # Small second half of title
        f = _font(FONT_SERIF_BOLD, 34)
        _draw_centered(draw, cx, 145, t2, f, (240, 240, 245, 255))
    elif layer == "B2":
        # Large dramatic zoom layer for second half
        f = _font(FONT_SERIF_BOLD, 56)
        _draw_centered(draw, w // 2, h // 2 - 36, t2, f, (230, 225, 235, 215))
    elif layer == "C":
        # Final combined stylized colored title card
        f1 = _font(FONT_SERIF_BOLD, 32)
        f2 = _font(FONT_SERIF_BOLD, 38)
        # Subtle shadow + crisp colored title
        _draw_centered(draw, cx + 2, 97, t1, f1, (10, 10, 15, 200))
        _draw_centered(draw, cx, 95, t1, f1, col1)
        _draw_centered(draw, cx + 2, 144, t2, f2, (10, 10, 15, 200))
        _draw_centered(draw, cx, 142, t2, f2, col2)

    return mpb.encode_mpb(canvas, orig, compress=True)


# ---------------------------------------------------------------------------
# 3. MUSTTL.DAT (Jukebox 54 Track Title Graphics inside mps2 archive)
# ---------------------------------------------------------------------------

MUSTTL_TRANSLATIONS: Dict[str, str] = {
    "MUS03.MPB": "GLAD NEWS",
    "MUS09.MPB": "LAKESIDE MANOR",
    "MUS11.MPB": "LOCKED ROOM",
    "MUS14.MPB": "SUDDEN SORROW",
    "MUS16.MPB": "FAR VOICE",
    "MUS17.MPB": "SUNBEAM",
    "MUS20.MPB": "COZY SECRET PLACE",
    "MUS23.MPB": "START TOMORROW",
    "MUS24.MPB": "TRUE CULPRIT",
    "MUS25.MPB": "WHITE HOUSE CHILD",
    "MUS26.MPB": "MOCKERY -THE CHALLENGE-",
    "MUS27.MPB": "BLIND SPOT",
    "MUS29.MPB": "BEYOND HESITATION",
    "MUS31.MPB": "HEARTFUL DEAR",
    "MUS32.MPB": "SNOWTONE",
    "MUS33.MPB": "RED LOSS",
    "MUS34.MPB": "LONG FAREWELL",
    "MUS37.MPB": "SIN & TRAP",
    "MUS38.MPB": "BRAVE LONER",
    "MUS45.MPB": "NOBLE SUNSET",
    "MUS46.MPB": "IN DOUBT",
    "MUS47.MPB": "START TOMORROW -midi-",
    "MUS48.MPB": "START TOMORROW -piano-",
    "MUS49.MPB": "LOST -In the white house-",
    "MUS50.MPB": "FEAST -Shanghai like-",
    "MUS52.MPB": "RULER SOARS!",
    "MUS54.MPB": "YOUR PROMISE",
}


def patch_musttl_dat(orig_dat: bytes) -> bytes:
    """Patch all 27 Japanese MUS*.MPB track titles inside MUSTTL.DAT (mps2 archive)."""
    assert orig_dat[:4] == b"mps2"
    cnt = struct.unpack("<I", orig_dat[4:8])[0]
    entries = []
    for i in range(cnt):
        off, sz = struct.unpack("<II", orig_dat[24 + i * 24 : 32 + i * 24])
        name = orig_dat[32 + i * 24 : 48 + i * 24].split(b"\x00", 1)[0].decode("ascii")
        blob = orig_dat[off : off + sz]
        if name in MUSTTL_TRANSLATIONS:
            title = MUSTTL_TRANSLATIONS[name]
            im = mpb.decode_mpb(blob)
            w, h = im.size
            canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            draw = ImageDraw.Draw(canvas)
            # Fit cleanly within canvas width (13px down to 9px if needed)
            fsize = 13
            while fsize >= 8:
                f = _font(FONT_SANS, fsize)
                bb = draw.textbbox((0, 0), title, font=f)
                if bb[2] - bb[0] <= w - 4:
                    break
                fsize -= 1
            draw.text((2, 3), title, font=f, fill=(216, 162, 151, 255))
            blob = mpb.encode_mpb(canvas, blob, compress=True)
        entries.append((name, blob))

    # Repack mps2 archive cleanly with 2048-byte alignment (matching original layout)
    header_sz = 24 + cnt * 24
    cur_off = (header_sz + 2047) & ~2047
    out = bytearray(b"\x00" * cur_off)
    out[:24] = orig_dat[:24]
    for i, (name, blob) in enumerate(entries):
        rec_off = 24 + i * 24
        struct.pack_into("<II", out, rec_off, cur_off, len(blob))
        nb = name.encode("ascii")[:16].ljust(16, b"\x00")
        out[rec_off + 8 : rec_off + 24] = nb
        out.extend(blob)
        pad = (-len(out)) & 2047
        if pad:
            out.extend(b"\x00" * pad)
        cur_off = len(out)
    return bytes(out)


# ---------------------------------------------------------------------------
# 4. End Credits (ROLL7_1..5 & ROLL_1,3,4,5_6,8)
# ---------------------------------------------------------------------------

ROLL7_CREDITS = {
    "ROLL7_1.MPB": [
        ("Character Design", ["Daisaku Kishigami"]),
        ("Scenario", ["Yuuki Nishinomiya"]),
        ("Composition", ["Misa Hashimoto"]),
    ],
    "ROLL7_2.MPB": [
        ("Direction", ["Ken Ishihara"]),
        ("Music & Sound", ["Misa Hashimoto"]),
        ("Programming", ["Masashi Kitamura"]),
    ],
    "ROLL7_3.MPB": [
        ("Background Art", ["Masaya Etou"]),
        ("Music Supervision", ["Saga Kazami"]),
        ("Public Relations", ["Shinobu Makino"]),
    ],
    "ROLL7_4.MPB": [
        ("Producers", ["Yoshiro Ohsaki", "Kenshi Kimura"]),
        ("Executive Producer", ["Noriyuki Munekiyo"]),
    ],
    "ROLL7_5.MPB": [
        ("Development", ["O-TWO Inc.", "System Prisma Inc."]),
        ("Publishing", ["FOG Inc."]),
    ],
}

ROLL_MAIN_CREDITS = [
    ("Character Design", ["Daisaku Kishigami"]),
    ("Scenario", ["Yuuki Nishinomiya", "Keiji Ikawa"]),
    ("Composition", ["Misa Hashimoto"]),
    ("Direction", ["Ken Ishihara", "Takeshi Kubo", "Masaya Etou"]),
    ("Music & Sound", ["Misa Hashimoto"]),
    ("Programming", ["Masashi Kitamura", "Chieko Nakai"]),
    ("Key Animation", ["Daisaku Kishigami", "Akemi Yamashiro"]),
    ("Graphics", ["Koichiro Miyanaga", "Shinichi Imafuku", "Ken Ishihara", "Takeshi Kubo", "Akemi Yamashiro"]),
    ("Background Art", ["Masaya Etou", "Hiroyuki Yamatani"]),
    ("Original Concept", ["Yuuki Nishinomiya", "Misa Hashimoto", "Ken Ishihara", "Daisaku Kishigami", "Masashi Kitamura", "Nekonita"]),
    ("Tuning & QA", ["Masashi Tamaki", "Taemi Kimura", "Yumiko Nakao", "Mika Asada", "Hiroki Tomino", "Masakatsu Urata", "Mika Ito"]),
    ("Special Thanks", ["Kawanakajima", "Aoya", "Yasushi Hasegawa", "Fumiko Hiratsuka", "Kohei Iwata", "Hiroko Matsubara", "Tomoko Kitamura", "Yuko Kitamura", "Susumu Sakurai", "Hiroshi Otori"]),
    ("Package Design", ["Daisaku Kishigami", "Hiroyuki Yamatani", "Yumiko Nakao"]),
    ("Music Supervision", ["Saga Kazami"]),
    ("Public Relations", ["Shinobu Makino"]),
    ("Producers", ["Yoshiro Ohsaki", "Kenshi Kimura"]),
    ("Executive Producer", ["Noriyuki Munekiyo"]),
    ("Cooperation", ["C.P.U. GO Ltd.", "Kakuu Ltd."]),
    ("Development", ["O-TWO Inc.", "System Prisma Inc."]),
    ("Publishing", ["FOG Inc."]),
]

ROLL8_CREDITS = [
    ("MISSINGPARTS Complete", ["~ STAFF ~"]),
    ("Character Design", ["Daisaku Kishigami"]),
    ("Scenario", ["Yuuki Nishinomiya"]),
    ("Composition & Direction", ["Misa Hashimoto"]),
    ("Programming", ["Masayoshi Narumi", "Kenta Asano", "Kentaro Taguchi", "Yu Kitajima"]),
    ("Key Animation", ["Daisaku Kishigami"]),
    ("Graphics", ["Takuma Tatsumi"]),
    ("Dev Direction", ["Ryosuke Yamashita"]),
    ("General Direction", ["Noriyuki Munekiyo"]),
    ("Sales", ["Kenzo Saruhashi", "Yukie Iwai", "Shuji Ota", "Mizuki Kumazaki", "Masaaki Nojiri", "Taro Koike", "Akio Tsuji", "Yumiko Sugiura"]),
    ("DTP Design", ["Yoshimi Shinoda"]),
    ("Public Relations", ["Yuko Minamitani", "Mizuki Kumazaki", "Natsumi Mishima"]),
    ("Web", ["Takehisa Okazaki", "Naoyuki Sahashi", "Shiro Uno", "Sayaka Oda"]),
    ("Special Thanks", ["Shinichi Ikeda"]),
    ("Producer", ["Mizuki Kumazaki"]),
    ("Executive Producers", ["Koichi Kitazumi", "Sohei Niikawa"]),
    ("Development", ["FOG Inc.", "O-TWO Inc.", "System Prisma Inc."]),
    ("Published by", ["Nippon Ichi Software, Inc."]),
]


def patch_roll7_mpb(orig: bytes, fn: str) -> bytes:
    img = mpb.decode_mpb(orig)
    canvas = Image.new("RGBA", img.size, (0, 0, 0, 255))
    draw = ImageDraw.Draw(canvas)
    blocks = ROLL7_CREDITS[fn]
    cx = 186
    f_role = _font(FONT_SANS, 11)
    f_name = _font(FONT_SANS_BOLD, 14)
    total_h = sum(18 + len(names) * 18 + 26 for _, names in blocks) - 26
    y = max(24, (248 - total_h) // 2)
    for role, names in blocks:
        _draw_centered(draw, cx, y, role, f_role, (195, 198, 208, 255))
        y += 18
        for name in names:
            _draw_centered(draw, cx, y, name, f_name, (245, 245, 248, 255))
            y += 18
        y += 26
    return mpb.encode_mpb(canvas, orig, compress=True)


def patch_roll_long_mpb(orig: bytes, is_roll8: bool = False) -> bytes:
    img = mpb.decode_mpb(orig)
    w, h = img.size
    bg = (0, 0, 0, 255) if is_roll8 else (0, 0, 0, 0)
    canvas = Image.new("RGBA", (w, h), bg)
    draw = ImageDraw.Draw(canvas)
    blocks = ROLL8_CREDITS if is_roll8 else ROLL_MAIN_CREDITS
    cx = 186 if is_roll8 else 248
    f_role = _font(FONT_SANS, 10)
    f_name = _font(FONT_SANS_BOLD, 12)
    # Spread blocks evenly across y = 20 .. h - 60
    total_lines = sum(1 + len(names) for _, names in blocks)
    gap = max(14, (h - 90 - total_lines * 16) // max(1, len(blocks) - 1))
    y = 20
    for role, names in blocks:
        _draw_centered(draw, cx, y, role, f_role, (195, 200, 212, 255))
        y += 16
        for name in names:
            _draw_centered(draw, cx, y, name, f_name, (245, 245, 248, 255))
            y += 16
        y += gap
    return mpb.encode_mpb(canvas, orig, compress=True)


# ---------------------------------------------------------------------------
# 5. Story Props, Search Engine, News Frame, Reports & Case Notes
# ---------------------------------------------------------------------------

def patch_signboard_mpb(orig: bytes) -> bytes:
    """Translate SIGNBOARD.MPB (立入禁止 -> NO ENTRY / BEYOND THIS POINT)."""
    img = mpb.decode_mpb(orig)
    draw = ImageDraw.Draw(img)
    # Clear inside of white sign (x=147..208, y=90..178) while keeping yellow border intact
    draw.polygon([(146, 94), (209, 86), (209, 181), (146, 175)], fill=(238, 240, 244, 255))
    f_big = _font(FONT_SANS_BOLD, 16)
    f_sm = _font(FONT_SANS_BOLD, 9)
    red = (182, 24, 24, 255)
    dark = (45, 45, 50, 255)
    _draw_centered(draw, 178, 100, "NO", f_big, red)
    _draw_centered(draw, 178, 120, "ENTRY", f_big, red)
    _draw_centered(draw, 178, 146, "BEYOND", f_sm, dark)
    _draw_centered(draw, 178, 158, "THIS POINT", f_sm, dark)
    return mpb.encode_mpb(img, orig, compress=True)


def patch_sokoku_mpb(orig: bytes) -> bytes:
    """Translate Five Elements diagram SOKOKU.MPB (木火土金水 -> Wood/Fire/Earth/Metal/Water)."""
    img = mpb.decode_mpb(orig)
    draw = ImageDraw.Draw(img)
    # Circle centers measured on 378x310:
    # Top 木: (104, 54), Right 火: (170, 104), Bottom-Right 土: (143, 180), Bottom-Left 金: (66, 180), Left 水: (39, 104)
    nodes = [
        (104, 54, "Wood"),
        (170, 104, "Fire"),
        (143, 180, "Earth"),
        (66, 180, "Metal"),
        (39, 104, "Water"),
    ]
    f = _font(FONT_SANS_BOLD, 10)
    for cx, cy, lbl in nodes:
        draw.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], fill=(0, 0, 0, 255))
        _draw_centered(draw, cx, cy - 6, lbl, f, (255, 255, 255, 255))
    return mpb.encode_mpb(img, orig, compress=True)


def patch_messenger_mpb(orig: bytes) -> bytes:
    """Translate MESSENGER.MPB / MESSENG_F.MPB toolbar labels & Online status."""
    img = mpb.decode_mpb(orig)
    draw = ImageDraw.Draw(img)
    blue_bar = img.getpixel((135, 103))
    f_sm = _font(FONT_SANS_COND, 8)
    f_st = _font(FONT_SANS, 9)
    # Top 4 icon labels (y=99..109)
    draw.rectangle([131, 99, 232, 109], fill=blue_bar)
    for cx, lbl in [(144, "Msg"), (169, "Chat"), (192, "Add"), (215, "Profile")]:
        _draw_centered(draw, cx, 99, lbl, f_sm, (235, 245, 255, 255))
    # Bottom status bar (オンライン -> Online)
    st_bg = img.getpixel((180, 183))
    draw.rectangle([140, 179, 190, 189], fill=st_bg)
    draw.text((141, 179), "Online", font=f_st, fill=(235, 245, 255, 255))
    return mpb.encode_mpb(img, orig, compress=True)


def patch_namecard_mpb(orig: bytes) -> bytes:
    """Translate Toshiya Shibata's business card NAMECARD.MPB."""
    img = mpb.decode_mpb(orig)
    draw = ImageDraw.Draw(img)
    # White card interior: (146..216, 86..184)
    draw.rectangle([147, 87, 215, 183], fill=(252, 252, 252, 255))
    f_role = _font(FONT_SANS, 8)
    f_name = _font(FONT_SERIF_BOLD, 13)
    f_addr = _font(FONT_SANS, 7)
    _draw_centered(draw, 181, 96, "Freelance", f_role, (70, 70, 75, 255))
    _draw_centered(draw, 181, 106, "Journalist", f_role, (70, 70, 75, 255))
    _draw_centered(draw, 181, 126, "Toshiya", f_name, (20, 20, 25, 255))
    _draw_centered(draw, 181, 142, "Shibata", f_name, (20, 20, 25, 255))
    _draw_centered(draw, 181, 166, "Yamato City", f_addr, (90, 90, 95, 255))
    return mpb.encode_mpb(img, orig, compress=True)


def patch_keruberos_mpb(orig: bytes) -> bytes:
    """Add crisp CERBERUS subtitle below the kanji clue 蹴邊露巣 in KERUBEROS.MPB."""
    img = mpb.decode_mpb(orig)
    draw = ImageDraw.Draw(img)
    # Keep the handwritten ateji kanji intact (since it's a kanji pun clue) and add clear English reading below!
    f = _font(FONT_SERIF_BOLD, 13)
    _draw_centered(draw, 181, 162, '"CERBERUS"', f, (35, 25, 15, 255))
    return mpb.encode_mpb(img, orig, compress=True)


BEYOND_QUERIES = {
    "BEYOND01.MPB": "Paper Knife",
    "BEYOND02.MPB": "Paper Knife  Antique",
    "BEYOND03.MPB": "Lullaby  China",
    "BEYOND04.MPB": "Jiro Shozawa",
    "BEYOND05.MPB": "Jiro Shozawa  Malpractice",
    "BEYOND06.MPB": "Shizuka Narumi  Slasher",
}


def patch_beyond_mpb(orig: bytes, fn: str) -> bytes:
    """Translate Beyond search engine query bar overlays BEYOND01..06.MPB."""
    img = mpb.decode_mpb(orig)
    draw = ImageDraw.Draw(img)
    draw.rectangle([103, 130, 263, 142], fill=(255, 255, 255, 255))
    f = _font(FONT_SANS, 10)
    draw.text((105, 130), BEYOND_QUERIES[fn], font=f, fill=(20, 20, 24, 255))
    return mpb.encode_mpb(img, orig, compress=True)


def patch_news_frame_mpb(orig: bytes) -> bytes:
    """Translate DD-Net Breaking News Archive browser frame NEWS_F / NEWS_F4..6.MPB."""
    img = mpb.decode_mpb(orig)
    draw = ImageDraw.Draw(img)
    # Top orange header bar (x=54..285, y=94..109)
    orange = img.getpixel((56, 100))
    draw.rectangle([56, 94, 282, 109], fill=orange)
    draw.text((62, 95), "Breaking News Archive [Jan-Aug]", font=_font(FONT_SANS_BOLD, 11), fill=(255, 255, 255, 255))

    # Top yellow breadcrumb bar (x=420..685, y=93..107)
    yellow = img.getpixel((380, 100))
    draw.rectangle([420, 93, 686, 107], fill=yellow)
    draw.text((442, 94), "Home >> News >> Breaking News Archive", font=_font(FONT_SANS, 10), fill=(20, 40, 195, 255))

    # Left sidebar months (3月..8月 + 第1週..第4週)
    f_mo = _font(FONT_SANS_BOLD, 8)
    f_wk = _font(FONT_SANS, 9)
    month_boxes = [
        (55, 158, "Mar", 4),
        (104, 158, "Apr", 4),
        (55, 217, "May", 4),
        (104, 217, "Jun", 4),
        (55, 276, "Jul", 4),
        (104, 276, "Aug", 3),
    ]
    for mx, my, mname, nwk in month_boxes:
        # Check if this month box actually exists in this NEWS_F variant
        col = img.getpixel((mx + 4, my + 12))
        if col[0] > 140 and col[1] < 130:  # orange sidebar tab
            draw.rectangle([mx + 1, my + 2, mx + 12, my + 45], fill=col)
            # Draw 3-letter month vertically stacked
            for li, ch in enumerate(mname):
                draw.text((mx + 3, my + 4 + li * 10), ch, font=f_mo, fill=(255, 255, 255, 255))
            yl = img.getpixel((mx + 20, my + 12))
            draw.rectangle([mx + 14, my + 2, mx + 45, my + 46], fill=yl)
            for wk in range(nwk):
                draw.text((mx + 16, my + 2 + wk * 11), f"Wk {wk + 1}", font=f_wk, fill=(25, 45, 210, 255))

    # Bottom search widget
    draw.rectangle([42, 406, 158, 422], fill=(255, 255, 255, 255))
    draw.text((46, 408), "Search by Keyword", font=_font(FONT_SANS, 10), fill=(30, 30, 35, 255))
    btn_bg = img.getpixel((86, 449))
    draw.rectangle([82, 444, 112, 456], fill=btn_bg)
    _draw_centered(draw, 97, 444, "Go", _font(FONT_SANS_BOLD, 10), (25, 25, 30, 255))

    return mpb.encode_mpb(img, orig, compress=True)


def patch_report_mpb(orig: bytes) -> bytes:
    """Translate Episode 5 Detective Report base form REPORT.MPB."""
    img = mpb.decode_mpb(orig)
    draw = ImageDraw.Draw(img)
    paper = img.getpixel((100, 15))
    # Title 調査報告書 + 9月 4日
    draw.rectangle([60, 20, 336, 48], fill=paper)
    _draw_centered(draw, 160, 24, "INVESTIGATION REPORT", _font(FONT_SANS_BOLD, 15), (35, 35, 38, 255))
    draw.text((292, 32), "Sep. 4", font=_font(FONT_SANS, 11), fill=(45, 45, 50, 255))

    # Row 1: 調査担当者 | 真神 恭介
    draw.rectangle([26, 54, 109, 70], fill=paper)
    draw.text((34, 55), "Investigator", font=_font(FONT_SANS_BOLD, 12), fill=(35, 35, 38, 255))
    draw.rectangle([118, 54, 330, 70], fill=paper)
    draw.text((146, 55), "Kyosuke Makami", font=_font(FONT_SANS, 13), fill=(35, 35, 38, 255))

    # Summary lines (y=74..102)
    draw.rectangle([26, 74, 335, 86], fill=paper)
    draw.rectangle([26, 88, 335, 100], fill=paper)
    f_sm = _font(FONT_SANS, 10)
    draw.text((28, 74), "Summary:", font=_font(FONT_SANS_BOLD, 10), fill=(142, 32, 32, 255))
    draw.text((80, 74), "Findings on Mr. Shozawa's movements since his", font=f_sm, fill=(35, 35, 38, 255))
    draw.text((28, 88), "medical license was revoked over 20 years ago:", font=f_sm, fill=(35, 35, 38, 255))

    return mpb.encode_mpb(img, orig, compress=True)


REPO_LINES: Dict[str, Tuple[int, str]] = {
    "REPO1_1.MPB": (113, "He appears to currently reside in Kamitoba, northern Toba City."),
    "REPO1_2.MPB": (113, "He appears to currently reside in Tokyo."),
    "REPO1_3.MPB": (113, "He appears to currently reside in Makuragasaki, southern Toba."),
    "REPO1_4.MPB": (113, "He appears to currently reside in Hazumi Town, northern Toba."),
    "REPO1_5.MPB": (113, "He appears to currently reside in Hokkaido."),
    "REPO1_6.MPB": (113, "Unfortunately, his current whereabouts remain unknown."),
    "REPO2_1.MPB": (154, "He is living off his personal savings."),
    "REPO2_2.MPB": (154, "He appears to be plotting revenge against someone."),
    "REPO2_3.MPB": (154, "He appears to be living under an assumed name."),
    "REPO2_4.MPB": (154, "He appears to be searching for someone."),
    "REPO2_5.MPB": (154, "He appears to be sheltered by someone."),
    "REPO2_6.MPB": (154, "We could not determine what he is currently doing."),
    "REPO3_1.MPB": (181, "Activity by a man believed to be him was seen 7 months ago."),
    "REPO3_2.MPB": (181, "His last confirmed activity was in the early Showa era."),
    "REPO3_3.MPB": (181, "Activity by a man believed to be him was seen 7 years ago."),
    "REPO3_4.MPB": (181, "Activity by a man believed to be him was seen 17 years ago."),
    "REPO3_5.MPB": (181, "Tracing his movements goes back seven generations."),
    "REPO3_6.MPB": (181, "We could not determine when his activity was last confirmed."),
    "REPO4_1.MPB": (222, "Reports indicate he is currently running a kimchi shop."),
    "REPO4_2.MPB": (222, "Reports say he is practicing medicine without a license."),
    "REPO4_3.MPB": (222, "Reports indicate he is involved in some shady dealings."),
    "REPO4_4.MPB": (222, "No information was found on his current occupation."),
}


def patch_repo_line_mpb(orig: bytes, fn: str) -> bytes:
    """Translate REPO1_1..REPO4_4.MPB transparent text overlays for REPORT.MPB."""
    img = mpb.decode_mpb(orig)
    canvas = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    y0, text = REPO_LINES[fn]
    f = _font(FONT_SANS, 10)
    lines = _wrap_text(draw, text, f, 306)
    for i, ln in enumerate(lines):
        draw.text((28, y0 + i * 14), ln, font=f, fill=(28, 28, 34, 255))
    return mpb.encode_mpb(canvas, orig, compress=True)


F_NOTES: Dict[str, Tuple[str, str]] = {
    "F_NOTE_01.MPB": ('"December Records"', 'Synopsis of drama "White Rose of Dawn"'),
    "F_NOTE_02.MPB": ('"Follow-Up"', "Map and dog's name"),
    "F_NOTE_03.MPB": ('"Surveillance"', "Mosquito larvae..."),
    "F_NOTE_04.MPB": ('"Roster"', "Continue board list (Gozo Kihara marked)"),
    "F_NOTE_05.MPB": ('"Priority List"', "Shrine maiden distribution map"),
    "F_NOTE_06.MPB": ('"Infinity"', "Diary: Why Kyoka studied abroad"),
    "F_NOTE_07.MPB": ('"Field Notes"', "Hiking trail map of somewhere"),
    "F_NOTE_08.MPB": ('"Illustrated Guide"', "Showa-era idol choreography"),
    "F_NOTE_09.MPB": ('"Top Secret"', "Invisible ink"),
    "F_NOTE_10.MPB": ('"Pending"', "Runaway case files - Hamelin?"),
    "F_NOTE_11.MPB": ('"For Filing"', "Spirit receipts"),
    "F_NOTE_12.MPB": ('"For Filing"', "Spirit receipts"),
    "F_NOTE_13.MPB": ('"Memo"', 'Note: "There are five stones..."'),
    "F_NOTE_14.MPB": ('"Catalog"', "Weird new beverage lineup"),
    "F_NOTE_15.MPB": ('"Treasures"', "Kyoka's childhood drawings"),
    "F_NOTE_16.MPB": ('"Case Report"', "Yokai Sunekosuri"),
    "F_NOTE_17.MPB": ('"Reported"', "Surefire Old Maid strategy"),
    "F_NOTE_18.MPB": ('"Unfiled"', "Address book copy (not the original)"),
    "F_NOTE_19.MPB": ('"Collection"', "Pressed flowers"),
    "F_NOTE_20.MPB": ('"A"', "Aoshima Syndicate org chart"),
    "F_NOTE_21.MPB": ('"Saved Clips"', "Koei Shipping import/export routes"),
    "F_NOTE_22.MPB": ('"Boundary Study"', "Pizza delivery range experiment"),
    "F_NOTE_23.MPB": ('"-----"', 'Note: "G must be the key stone..."'),
    "F_NOTE_24.MPB": ('"Mail Order"', "Kasagi Pharma wholesale catalog"),
    "F_NOTE_25.MPB": ('"Misc."', 'Notes: "M->A->Y->?" "Is G the key?"'),
    "F_NOTE_26.MPB": ('"Mystery List"', "Stray dog - was it at Hard Luck?"),
    "F_NOTE_27.MPB": ('"Medical Log"', "Yurin Hospital card & doctor roster"),
    "F_NOTE_28.MPB": ('"Memories"', "Katsuko Narumi's wartime diary"),
    "F_NOTE_29.MPB": ('"Schedule"', "Gozo Kihara's schedule"),
    "F_NOTE_30.MPB": ('"Transplant"', "Organ transplant log & Makuragasaki"),
    "F_NOTE_31.MPB": ('"Unclassified"', "Kyoka's 5th-grade report card"),
    "F_NOTE_32.MPB": ('"Layout Map"', "Nakazaki Syndicate base map"),
}


def patch_f_note_mpb(orig: bytes, fn: str) -> bytes:
    """Translate Episode 6 case folder notes F_NOTE_01..32.MPB (all transparent text overlays)."""
    img = mpb.decode_mpb(orig)
    title, body = F_NOTES[fn]
    f_t = _font(FONT_SANS_BOLD, 12)
    f_b = _font(FONT_SANS, 10)
    bb = img.getchannel("A").getbbox()
    x0 = bb[0] if bb else 80
    y0 = bb[1] if bb else 85
    canvas = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    if fn == "F_NOTE_03.MPB":
        draw.text((x0, y0), title, font=_font(FONT_SANS_BOLD, 9), fill=(55, 55, 60, 255))
        draw.text((x0 + 16, y0 + 11), body, font=_font(FONT_SANS, 8), fill=(65, 65, 70, 255))
    else:
        draw.text((x0, y0), title, font=f_t, fill=(18, 18, 22, 255))
        draw.text((x0 + 8, y0 + 16), body, font=f_b, fill=(22, 22, 28, 255))
    return mpb.encode_mpb(canvas, orig, compress=True)


# ---------------------------------------------------------------------------
# Master Entrypoint
# ---------------------------------------------------------------------------

def patch_all_graphics(orig_dat_path: str) -> Dict[str, bytes]:
    """Return {DATA.DAT filename: patched bytes} for all UI/title/jukebox/credits/report/note/prop graphics."""
    repls: Dict[str, bytes] = {}
    idx = {e.name.upper(): e.name for e in pspfs.read_index(orig_dat_path)}

    def get(name: str) -> bytes:
        return pspfs.read_file(orig_dat_path, idx[name.upper()])

    # Core UI & system
    repls["OCG_PT.IMY"] = patch_ocg_pt_imy(get("OCG_PT.IMY"))
    repls["OCG_BG.MPB"] = patch_ocg_bg_mpb(get("OCG_BG.MPB"))
    repls["ATTENT.MPB"] = patch_attent_mpb(get("ATTENT.MPB"))
    for mfn in ("MAIL1.MPB", "MAIL2.MPB", "MAIL4.MPB", "MAIL5.MPB"):
        repls[mfn] = patch_mail_bg_mpb(get(mfn))
    repls["S6WARNING.MPB"] = patch_s6warning_mpb(get("S6WARNING.MPB"))
    repls["RANKBASE.MPB"] = patch_rankbase_mpb(get("RANKBASE.MPB"))

    # Episode title cards
    repls["TIT01.MPB"] = patch_tit_mpb(get("TIT01.MPB"), 1)
    repls["TIT02.MPB"] = patch_tit_mpb(get("TIT02.MPB"), 2)
    for ep in range(1, 7):
        for suf in ("A1", "A2", "B1", "B2", "C"):
            fn = f"TTL{ep}{suf}.MPB"
            repls[fn] = patch_ttl_mpb(get(fn), ep, suf)

    # Jukebox track titles archive
    repls["MUSTTL.DAT"] = patch_musttl_dat(get("MUSTTL.DAT"))

    # End credits
    for r7 in ROLL7_CREDITS:
        repls[r7] = patch_roll7_mpb(get(r7), r7)
    for rl in ("ROLL_1.MPB", "ROLL_3.MPB", "ROLL_4.MPB", "ROLL_5_6.MPB"):
        repls[rl] = patch_roll_long_mpb(get(rl), is_roll8=False)
    repls["ROLL_8.MPB"] = patch_roll_long_mpb(get("ROLL_8.MPB"), is_roll8=True)

    # Props, search bars, news frame
    repls["SIGNBOARD.MPB"] = patch_signboard_mpb(get("SIGNBOARD.MPB"))
    repls["SOKOKU.MPB"] = patch_sokoku_mpb(get("SOKOKU.MPB"))
    repls["MESSENGER.MPB"] = patch_messenger_mpb(get("MESSENGER.MPB"))
    repls["MESSENG_F.MPB"] = patch_messenger_mpb(get("MESSENG_F.MPB"))
    repls["NAMECARD.MPB"] = patch_namecard_mpb(get("NAMECARD.MPB"))
    repls["KERUBEROS.MPB"] = patch_keruberos_mpb(get("KERUBEROS.MPB"))
    for bfn in BEYOND_QUERIES:
        repls[bfn] = patch_beyond_mpb(get(bfn), bfn)
    for nfn in ("NEWS_F.MPB", "NEWS_F4.MPB", "NEWS_F5.MPB", "NEWS_F6.MPB"):
        repls[nfn] = patch_news_frame_mpb(get(nfn))

    # Episode 5 report + 22 lines
    repls["REPORT.MPB"] = patch_report_mpb(get("REPORT.MPB"))
    for rfn in REPO_LINES:
        repls[rfn] = patch_repo_line_mpb(get(rfn), rfn)

    # Episode 6 32 case folder notes
    for ffn in F_NOTES:
        repls[ffn] = patch_f_note_mpb(get(ffn), ffn)

    return repls


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dat = os.path.join(base, "extracted/PSP_GAME/USRDIR/DATA.DAT")
    out = patch_all_graphics(dat)
    orig_idx = {e.name.upper(): e.size for e in pspfs.read_index(dat)}
    tot_orig = sum(orig_idx[k.upper()] for k in out)
    tot_new = sum(len(v) for v in out.values())
    print(f"Patched {len(out)} graphic archives/files: orig={tot_orig/1024:.1f}KB -> new={tot_new/1024:.1f}KB (delta={(tot_new-tot_orig)/1024:+.1f}KB)")
