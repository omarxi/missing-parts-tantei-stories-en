"""Renderer & patcher for all 57 DD-Net news articles, 57 zoomed snapshots, and 27 in-game web pages."""

import json
import os
import re
from typing import Dict, List, Tuple
from PIL import Image, ImageDraw, ImageFont

import mpb
import pspfs
from patch_graphics import (
    FONT_SANS,
    FONT_SANS_BOLD,
    FONT_SANS_COND,
    FONT_SERIF,
    FONT_SERIF_BOLD,
    _draw_centered,
    _draw_outlined,
    _font,
    _wrap_text,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEWS_WEB_JSON = os.path.join(BASE_DIR, "news_web_tl.json")


def _load_tl() -> dict:
    with open(NEWS_WEB_JSON, "r", encoding="utf-8") as f:
        return json.load(f)


def _draw_wrapped_around_photo(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    x_full: int,
    x_beside: int,
    x_right: int,
    y_start: int,
    y_photo_bottom: int,
    y_max: int,
    line_h: int,
    fill=(22, 22, 26, 255),
) -> int:
    """Flow multi-paragraph English text around a left-floated photo box, auto-shrinking font if needed."""
    y = y_start
    for p_idx, para in enumerate(text.split("\n")):
        para = para.strip()
        if not para:
            continue
        words = para.split()
        wi = 0
        while wi < len(words) and y + line_h <= y_max:
            lx = x_beside if y < y_photo_bottom else x_full
            max_w = x_right - lx
            cur = words[wi]
            wi += 1
            while wi < len(words):
                cand = cur + " " + words[wi]
                bb = draw.textbbox((0, 0), cand, font=font)
                if bb[2] - bb[0] <= max_w:
                    cur = cand
                    wi += 1
                else:
                    break
            draw.text((lx, y), cur, font=font, fill=fill)
            y += line_h
        if p_idx < len(text.split("\n")) - 1:
            y += max(2, line_h // 4)
    return y


def _fit_wrapped_around_photo(
    img: Image.Image,
    text: str,
    x_full: int,
    x_beside: int,
    x_right: int,
    y_start: int,
    y_photo_bottom: int,
    y_max: int,
    start_size: int = 12,
    min_size: int = 8,
    fill=(22, 22, 26, 255),
) -> None:
    """Pick the largest font size that fits the entire text inside y_start..y_max, then draw it."""
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    chosen_sz = min_size
    for sz in range(start_size, min_size - 1, -1):
        f = _font(FONT_SANS, sz)
        lh = sz + 3
        y = y_start
        ok = True
        paras = [p.strip() for p in text.split("\n") if p.strip()]
        for pi, para in enumerate(paras):
            words = para.split()
            wi = 0
            while wi < len(words):
                if y + lh > y_max:
                    ok = False
                    break
                lx = x_beside if y < y_photo_bottom else x_full
                max_w = x_right - lx
                cur = words[wi]
                wi += 1
                while wi < len(words):
                    cand = cur + " " + words[wi]
                    bb = tmp.textbbox((0, 0), cand, font=f)
                    if bb[2] - bb[0] <= max_w:
                        cur = cand
                        wi += 1
                    else:
                        break
                y += lh
            if not ok:
                break
            if pi < len(paras) - 1:
                y += max(2, lh // 4)
        if ok:
            chosen_sz = sz
            break

    draw = ImageDraw.Draw(img)
    f = _font(FONT_SANS, chosen_sz)
    _draw_wrapped_around_photo(
        draw, text, f, x_full, x_beside, x_right, y_start, y_photo_bottom, y_max, chosen_sz + 3, fill=fill
    )


# ---------------------------------------------------------------------------
# 1. NPAST01..27 (DD-Net Breaking News Archive, 682x496)
# ---------------------------------------------------------------------------

def _translate_npast_chrome(img: Image.Image) -> None:
    draw = ImageDraw.Draw(img)
    orange = img.getpixel((50, 90))
    yellow = img.getpixel((300, 90))
    # Top orange title bar (x=42..255, y=82..97)
    draw.rectangle([42, 82, 250, 96], fill=orange)
    draw.text((48, 83), "Breaking News Archive [Jan-Aug]", font=_font(FONT_SANS_BOLD, 10), fill=(255, 255, 255, 255))
    # Top yellow breadcrumb (x=370..608, y=81..95)
    draw.rectangle([370, 81, 608, 95], fill=yellow)
    draw.text((385, 82), "Home >> News >> Breaking News Archive", font=_font(FONT_SANS, 9), fill=(25, 45, 200, 255))
    # Left sidebar month/week links (6 orange+yellow boxes)
    f_mo = _font(FONT_SANS_BOLD, 7)
    f_wk = _font(FONT_SANS, 8)
    # Detect whether sidebar starts at 2月 (Feb-Jul) or 3月 (Mar-Aug) — use generic M1..M6 labels matching original
    boxes = [
        (49, 138, "Feb"), (92, 138, "Mar"),
        (49, 191, "Apr"), (92, 191, "May"),
        (49, 244, "Jun"), (92, 244, "Jul"),
    ]
    for mx, my, mname in boxes:
        c = img.getpixel((mx + 4, my + 12))
        if c[0] > 140 and c[1] < 130:
            draw.rectangle([mx + 1, my + 2, mx + 10, my + 42], fill=c)
            for li, ch in enumerate(mname):
                draw.text((mx + 2, my + 3 + li * 9), ch, font=f_mo, fill=(255, 255, 255, 255))
            yl = img.getpixel((mx + 16, my + 12))
            draw.rectangle([mx + 12, my + 2, mx + 40, my + 43], fill=yl)
            for wk in range(4):
                draw.text((mx + 13, my + 2 + wk * 10), f"Wk {wk + 1}", font=f_wk, fill=(25, 45, 205, 255))
    # Bottom search label & button
    draw.rectangle([36, 358, 138, 372], fill=(255, 255, 255, 255))
    draw.text((40, 359), "Search by Keyword", font=_font(FONT_SANS, 9), fill=(30, 30, 35, 255))
    btn_c = img.getpixel((86, 398))
    draw.rectangle([74, 394, 98, 405], fill=btn_c)
    _draw_centered(draw, 86, 394, "Go", _font(FONT_SANS_BOLD, 9), (25, 25, 30, 255))


def render_npast(orig_img: Image.Image, art: dict) -> Image.Image:
    img = orig_img.copy()
    _translate_npast_chrome(img)
    draw = ImageDraw.Draw(img)
    white = (255, 255, 255, 255)

    # Save left-floated photo box (x=156..216, y=151..226)
    photo = orig_img.crop((156, 151, 216, 226))
    # Check if there actually is a photo there (non-white pixels)
    has_photo = any(p[0] < 245 or p[1] < 245 or p[2] < 245 for p in list(photo.getdata())[::15])

    # Clear date header (x=160..360, y=103..120)
    draw.rectangle([160, 103, 380, 120], fill=white)
    if art.get("date"):
        draw.text((196, 104), art["date"], font=_font(FONT_SANS_BOLD, 12), fill=(30, 30, 35, 255))

    # Clear headline & body area (x=154..614, y=130..412)
    draw.rectangle([154, 130, 614, 412], fill=white)
    if has_photo:
        img.paste(photo, (156, 151))

    # Draw headline (auto-fit width)
    hl = art["headline"]
    hsz = 14
    while hsz > 10:
        fh = _font(FONT_SANS_BOLD, hsz)
        bb = draw.textbbox((0, 0), hl, font=fh)
        if bb[2] - bb[0] <= 452:
            break
        hsz -= 1
    draw.text((158, 132), hl, font=_font(FONT_SANS_BOLD, hsz), fill=(35, 35, 40, 255))

    # Flow body around photo
    _fit_wrapped_around_photo(
        img,
        art["body"],
        x_full=158,
        x_beside=222 if has_photo else 158,
        x_right=608,
        y_start=154,
        y_photo_bottom=230 if has_photo else 154,
        y_max=408,
        start_size=12,
        min_size=8,
    )
    return img


# ---------------------------------------------------------------------------
# 2. NTOP02..13, NTOP4_1..6_6 (DDD MinbowsMedia Breaking News, 682x496)
# ---------------------------------------------------------------------------

def _translate_ddd_chrome(img: Image.Image) -> None:
    draw = ImageDraw.Draw(img)
    white = (255, 255, 255, 255)
    orange = img.getpixel((175, 100))

    # Logo subtitle
    draw.rectangle([42, 98, 144, 112], fill=white)
    draw.text((46, 99), "MinbowsMedia Guide", font=_font(FONT_SANS_BOLD, 9), fill=(25, 25, 30, 255))

    # Search bar label & button
    draw.rectangle([150, 97, 198, 110], fill=orange)
    draw.text((151, 98), ">> Search", font=_font(FONT_SANS_BOLD, 8), fill=white)
    btn_c = img.getpixel((396, 102))
    draw.rectangle([386, 97, 407, 107], fill=btn_c)
    _draw_centered(draw, 396, 97, "Go", _font(FONT_SANS_BOLD, 8), (25, 25, 30, 255))

    # Nav tabs
    tabs = [
        (40, 88, "Home"),
        (92, 140, "Mail"),
        (144, 192, "Search"),
        (196, 244, "News"),
        (248, 296, "Shop"),
        (300, 348, "Money"),
        (352, 400, "Chat"),
    ]
    f_tab = _font(FONT_SANS_BOLD, 9)
    for x0, x1, lbl in tabs:
        draw.rectangle([x0 + 2, 116, x1 - 2, 128], fill=white)
        _draw_centered(draw, (x0 + x1) // 2, 117, lbl, f_tab, (70, 70, 78, 255))

    # Left sidebar header yellow bar
    yl = img.getpixel((50, 140))
    draw.rectangle([40, 136, 152, 148], fill=yl)
    draw.text((42, 137), "Minbows Media Top", font=_font(FONT_SANS_BOLD, 9), fill=(30, 30, 35, 255))

    # Green Mind Player box (keep "10" artwork at y=200..244!)
    grn = img.getpixel((44, 168))
    draw.rectangle([40, 166, 148, 200], fill=grn)
    f_g = _font(FONT_SANS_BOLD, 8)
    draw.text((42, 167), "Version 10 is here!!", font=f_g, fill=(15, 35, 15, 255))
    draw.text((42, 178), "Loaded with media &", font=f_g, fill=(15, 35, 15, 255))
    draw.text((42, 189), "analog sound tools.", font=f_g, fill=(15, 35, 15, 255))
    draw.rectangle([40, 244, 148, 258], fill=grn)
    draw.text((42, 246), "Download Now (Free)", font=f_g, fill=(15, 35, 15, 255))

    # Internet Radio box
    or_sb = img.getpixel((50, 265))
    draw.rectangle([40, 261, 148, 272], fill=or_sb)
    draw.text((43, 261), "Internet Radio", font=_font(FONT_SANS_BOLD, 9), fill=white)
    draw.rectangle([40, 274, 148, 314], fill=white)
    draw.text((42, 277), "Listen to radio worldwide.", font=_font(FONT_SANS, 8), fill=(40, 40, 45, 255))
    draw.text((64, 298), "Station Guide", font=_font(FONT_SANS, 8), fill=(35, 55, 180, 255))

    # Content Categories
    draw.rectangle([40, 317, 148, 328], fill=or_sb)
    draw.text((43, 317), "Categories", font=_font(FONT_SANS_BOLD, 9), fill=white)
    draw.rectangle([40, 330, 148, 422], fill=white)
    cats = ["Featured", "News", "Finance", "Music", "Entertainment", "Sports", "Culture", "World (EN)"]
    f_cat = _font(FONT_SANS, 8)
    for i, c in enumerate(cats):
        draw.text((42, 332 + i * 11), f"- {c}", font=f_cat, fill=(30, 30, 45, 255))

    # Breaking News bar (x=162..610, y=136..148)
    or_bn = img.getpixel((175, 140))
    draw.rectangle([162, 136, 300, 148], fill=or_bn)
    draw.text((166, 137), "Breaking News", font=_font(FONT_SANS_BOLD, 9), fill=white)

    # Bottom Sports News strip (scan y=355..415 for the orange Sports News bar!)
    sp_y = None
    for sy in range(355, 415):
        r, g, b, _ = img.getpixel((175, sy))
        if r > 160 and (r - b) > 90:
            sp_y = sy
            break
    if sp_y is not None:
        sp_col = img.getpixel((175, sp_y + 2))
        draw.rectangle([162, sp_y, 310, sp_y + 12], fill=sp_col)
        draw.text((166, sp_y + 1), "Sports News", font=_font(FONT_SANS_BOLD, 9), fill=white)
        draw.rectangle([162, sp_y + 14, 512, min(img.height - 8, sp_y + 72)], fill=white)
        f_sp = _font(FONT_SANS_BOLD, 8)
        sports = [
            'Ninja "Habutori" Asst. Wins 7 Straight in Blowout',
            "Ogi-Minamishima Scores Hat Trick in 8 Minutes",
            "Momokyon Nakanishi Sets World Record at Osaka Bid",
            "Man Who Lifted a Horse Challenges Two Horses!!",
        ]
        for i, sp in enumerate(sports):
            draw.text((166, sp_y + 18 + i * 11), sp, font=f_sp, fill=(35, 35, 45, 255))


def render_ntop(orig_img: Image.Image, art: dict) -> Image.Image:
    img = orig_img.copy()
    _translate_ddd_chrome(img)
    draw = ImageDraw.Draw(img)
    white = (255, 255, 255, 255)

    # Save left portrait/photo box (x=163..235, y=176..268)
    photo = orig_img.crop((163, 176, 235, 268))
    has_photo = any(p[0] < 245 or p[1] < 245 or p[2] < 245 for p in list(photo.getdata())[::15])

    # Clear article area (x=160..608, y=151..392)
    draw.rectangle([160, 151, 608, 392], fill=white)
    if has_photo:
        img.paste(photo, (163, 176))

    # Draw underlined blue headline
    hl = art["headline"]
    hsz = 15
    while hsz > 10:
        fh = _font(FONT_SANS_BOLD, hsz)
        bb = draw.textbbox((0, 0), hl, font=fh)
        if bb[2] - bb[0] <= 440:
            break
        hsz -= 1
    fh = _font(FONT_SANS_BOLD, hsz)
    bb = draw.textbbox((164, 154), hl, font=fh)
    draw.text((164, 154), hl, font=fh, fill=(18, 42, 220, 255))
    draw.line([(bb[0], bb[3] + 1), (bb[2], bb[3] + 1)], fill=(18, 42, 220, 255), width=1)

    _fit_wrapped_around_photo(
        img,
        art["body"],
        x_full=164,
        x_beside=242 if has_photo else 164,
        x_right=602,
        y_start=178,
        y_photo_bottom=274 if has_photo else 178,
        y_max=388,
        start_size=13,
        min_size=8,
    )
    return img


def render_sn_snapshot(orig_sn: Image.Image, patched_page: Image.Image, is_npast: bool) -> Image.Image:
    """Paste the patched NPAST/NTOP viewport cleanly inside the SN0WEB/SN1WEB browser frame."""
    sn = orig_sn.copy()
    if is_npast:
        # Original NPAST active page is (24, 66, 636, 444) -> fits SN0WEB inner frame (39, 73, 687, 504)
        src = patched_page.crop((24, 66, 636, 444))
        resized = src.resize((648, 431), Image.LANCZOS)
        sn.paste(resized, (39, 73))
    else:
        # Original NTOP active page is (32, 62, 616, 466) -> fits SN1WEB inner frame (39, 73, 687, 504)
        src = patched_page.crop((32, 62, 616, 466))
        resized = src.resize((648, 431), Image.LANCZOS)
        sn.paste(resized, (39, 73))
    return sn


# ---------------------------------------------------------------------------
# 3. Dedicated Renderers for All 27 In-Game Websites (WEB*.MPB)
# ---------------------------------------------------------------------------

def render_web_page(fn: str, orig_img: Image.Image, pg: dict) -> Image.Image:
    img = orig_img.copy()
    w, h = img.size
    draw = ImageDraw.Draw(img)
    white = (255, 255, 255, 255)
    black = (0, 0, 0, 255)
    lines: List[str] = pg["lines"]

    # --- Story-critical clue & riddle pages (bespoke pixel-matched designs!) ---
    if fn == "WEB17.MPB":
        # Episode 3 Lullaby lyrics on pale yellow page (372x310, active 360x272)
        yl = orig_img.getpixel((10, 10))
        draw.rectangle([0, 0, 361, 272], fill=yl)
        f = _font(FONT_SERIF, 8)
        dark = (40, 38, 30, 255)
        # 3 stanzas on left column (cx=92), 3 stanzas on right column (cx=268)
        left_stanzas = lines[:3]
        right_stanzas = lines[3:6]
        y = 34
        for st in left_stanzas:
            for ln in st.split("\n"):
                _draw_centered(draw, 92, y, ln.strip(), f, dark)
                y += 12
            y += 14
        y = 54
        for st in right_stanzas:
            for ln in st.split("\n"):
                _draw_centered(draw, 268, y, ln.strip(), f, dark)
                y += 12
            y += 14
        return img

    if fn == "WEB25.MPB":
        # Episode 6 Final Banquet Castle Bomb Riddle on pure black!
        draw.rectangle([0, 0, 361, 272], fill=black)
        f_hdr = _font(FONT_SERIF_BOLD, 10)
        f_col = _font(FONT_SERIF, 9)
        col_w = (238, 238, 242, 255)
        # Top 4-line intro centered
        y = 26
        for ln in lines[:4]:
            _draw_centered(draw, 180, y, ln, f_hdr, col_w)
            y += 13
        # 6 clue pairs in 2 columns (3 left, 3 right)
        clue_lines = lines[4:16]
        pairs = [(clue_lines[i], clue_lines[i + 1]) for i in range(0, min(12, len(clue_lines) - 1), 2)]
        for idx, (a, b) in enumerate(pairs):
            col_i = idx // 3
            row_i = idx % 3
            x0 = 14 if col_i == 0 else 188
            ry = 94 + row_i * 34
            for sub_i, sub in enumerate(_wrap_text(draw, f"{a} {b}", f_col, 162)[:3]):
                draw.text((x0, ry + sub_i * 10), sub, font=f_col, fill=col_w)
        # Bottom closing lines centered
        y = 200
        for ln in lines[16:]:
            _draw_centered(draw, 180, y, ln, f_hdr, col_w)
            y += 13
        return img

    if fn == "WEB26.MPB":
        # Unsolved Case Files (black bg, red title, white paragraphs, vertical gray title on right, blue TOP)
        draw.rectangle([0, 0, 361, 272], fill=black)
        # Draw subtle vertical "UNSOLVED CASE FILES" watermark on right (x=275..345)
        wm = Image.new("RGBA", (220, 70), (0, 0, 0, 0))
        wdr = ImageDraw.Draw(wm)
        wdr.text((4, 2), "UNSOLVED", font=_font(FONT_SERIF_BOLD, 28), fill=(120, 120, 125, 255))
        wdr.text((4, 34), "CASE FILES", font=_font(FONT_SERIF_BOLD, 24), fill=(105, 105, 110, 255))
        rot_wm = wm.rotate(90, expand=True)
        img.alpha_composite(rot_wm, (274, 24))
        draw = ImageDraw.Draw(img)
        # Red headline
        hl = lines[1] if len(lines) > 1 else pg["title"]
        f_hl = _font(FONT_SANS_BOLD, 10)
        for i, ln in enumerate(_wrap_text(draw, hl, f_hl, 252)):
            draw.text((18, 36 + i * 13), ln, font=f_hl, fill=(225, 24, 24, 255))
        # White body paragraphs
        body = "\n".join(lines[2:-1]) if len(lines) > 3 else "\n".join(lines[1:])
        _fit_wrapped_around_photo(
            img, body, x_full=22, x_beside=22, x_right=268, y_start=66, y_photo_bottom=66, y_max=232,
            start_size=10, min_size=8, fill=(235, 235, 240, 255),
        )
        draw.text((196, 236), "TOP", font=_font(FONT_SANS_BOLD, 10), fill=(60, 80, 230, 255))
        draw.line([(196, 248), (218, 248)], fill=(60, 80, 230, 255), width=1)
        return img

    if fn in ("WEB16.MPB", "WEB16A.MPB", "WEB16B.MPB", "WEB16C.MPB", "WEB20.MPB"):
        # Underground FlasH BBS Pro (preserve red/orange left border x=0..48 & bottom icons y>=210!)
        draw.rectangle([52, 36, 340, 56], fill=black)
        draw.rectangle([140, 64, 260, 75], fill=black)
        draw.rectangle([128, 77, 170, 85], fill=black)
        draw.rectangle([76, 89, 294, 102], fill=white)
        draw.rectangle([66, 104, 306, 198], fill=black)

        f_sm = _font(FONT_SANS, 9)
        f_b = _font(FONT_SANS_BOLD, 10)
        f_msg = _font(FONT_SANS, 10)
        top_title = "Thank you for your cooperation." if fn == "WEB20.MPB" else "Antique Paper Knife - Item/Info Wanted"
        draw.text((54, 44), top_title, font=f_sm, fill=(235, 235, 240, 255))
        draw.text((246, 38), "Thread", font=_font(FONT_SANS, 8), fill=(215, 215, 220, 255))
        draw.text((150, 65), "Reply", font=_font(FONT_SANS, 8), fill=(235, 220, 65, 255))
        draw.text((186, 65), "|", font=_font(FONT_SANS, 8), fill=(200, 200, 205, 255))
        draw.text((196, 65), "List", font=_font(FONT_SANS, 8), fill=(65, 195, 235, 255))
        draw.text((129, 76), "None", font=_font(FONT_SANS, 8), fill=(225, 225, 230, 255))

        if fn in ("WEB16.MPB", "WEB16A.MPB"):
            post_hdr = "Antique Paper Knife - Wanted"
            post_body = "Made of silver, shaped like an Eastern dragon.\nThe dragon holds a blue jewel.\nWill pay cash on the spot for the real item."
        elif fn in ("WEB16B.MPB", "WEB16C.MPB"):
            post_hdr = "1st STAGE"
            post_body = "Letting your own HQ get raided —\ncarelessness is your worst enemy, Detective.\n\nI've taken the first move.\nNow then, let's continue our game.\n                                       — Wei Yikai"
        else:
            post_hdr = "Thank you for your cooperation."
            post_body = "Item safely acquired.\nThank you very much for your help.\n\nP.S. Let's meet again soon."

        _draw_centered(draw, 185, 90, post_hdr, f_b, (20, 20, 25, 255))
        y = 108
        for ln in post_body.split("\n"):
            draw.text((74, y), ln, font=f_msg, fill=(235, 230, 45, 255))
            y += 14
        return img

    if fn in ("WEB12.MPB", "WEB12C.MPB", "WEB12_DC_2.MPB", "WEB12B_DC_3.MPB"):
        # MagaNet newsletter directory (372x310 OR 744x558 2x scale!)
        sc = 2 if w > 500 else 1
        bg_lav = orig_img.getpixel((10, 10))
        # Preserve MagaNet cloud logo at top-left (x=20..82, y=34..66 scaled by sc)
        # Clear subtitle, 3 top buttons, info banner, and card text cleanly!
        draw.rectangle([82 * sc, 52 * sc, 334 * sc, 66 * sc], fill=white)
        draw.text((86 * sc, 54 * sc), "Find your own e-mail magazine!", font=_font(FONT_SANS, 8 * sc), fill=(60, 60, 70, 255))
        # 3 pastel buttons
        for bx, col, lbl in [
            (244, (255, 224, 150, 255), "Subscribe"),
            (274, (165, 245, 165, 255), "Publish"),
            (304, (250, 195, 230, 255), "Cancel"),
        ]:
            draw.rectangle([bx * sc, 53 * sc, (bx + 26) * sc, 65 * sc], fill=col)
            _draw_centered(draw, int((bx + 13) * sc), 55 * sc, lbl, _font(FONT_SANS_COND, 6 * sc), (40, 40, 50, 255))
        # Sub-banner
        draw.rectangle([24 * sc, 68 * sc, 338 * sc, 80 * sc], fill=bg_lav)
        draw.text((28 * sc, 70 * sc), "Reader-Recommended E-Magazines  [Showing All]", font=_font(FONT_SANS_BOLD, 8 * sc), fill=(30, 35, 65, 255))

        # Parse magazine cards from lines (pairs of [No.xxxx] Title + description)
        cards = []
        i = 0
        while i < len(lines):
            m = re.match(r"^\[?(No\.\d+)\]?\s*(.+?)(?:\s*\|\s*\[.*)?$", lines[i])
            if m:
                code, title = m.group(1), m.group(2).strip()
                desc = lines[i + 1] if i + 1 < len(lines) and not lines[i + 1].startswith("[No.") else ""
                cards.append((code, title, desc))
                i += 2 if desc else 1
            else:
                i += 1
        # Render up to 8 cards in 2x4 grid matching exact original card coordinates!
        cyan = (178, 242, 252, 255)
        for ci, (code, title, desc) in enumerate(cards[:8]):
            col_i = ci % 2
            row_i = ci // 2
            x0 = (28 if col_i == 0 else 184) * sc
            y0 = (83 + row_i * 36) * sc
            cw = 152 * sc
            draw.rectangle([x0, y0, x0 + cw, y0 + 14 * sc], fill=cyan)
            draw.rectangle([x0, y0 + 14 * sc, x0 + cw, y0 + 31 * sc], fill=white)
            draw.text((x0 + 3 * sc, y0 + 3 * sc), f"[{code}]", font=_font(FONT_SANS, 6 * sc), fill=(40, 70, 200, 255))
            draw.text((x0 + 34 * sc, y0 + 1 * sc), title[:20], font=_font(FONT_SANS_BOLD, 8 * sc), fill=(30, 50, 215, 255))
            draw.text((x0 + 122 * sc, y0 + 3 * sc), "[ ] Sub", font=_font(FONT_SANS, 6 * sc), fill=(30, 35, 45, 255))
            # Wrap description in 2 lines
            f_d = _font(FONT_SANS, 6 * sc)
            for li, dln in enumerate(_wrap_text(draw, desc, f_d, cw - 8 * sc)[:2]):
                draw.text((x0 + 4 * sc, y0 + (15 + li * 7) * sc), dln, font=f_d, fill=(30, 30, 35, 255))
        return img

    if fn == "WEB13.MPB":
        # DDD MinbowsMedia Guide special article (Jinroku Aoshima murdered at home)
        _translate_ddd_chrome(img)
        # Clear top orange ad banner (y=130..154) and "Streaming Feature" / "News & Topics" bars
        or_ad = orig_img.getpixel((100, 140))
        draw.rectangle([40, 130, 610, 154], fill=or_ad)
        draw.text((135, 133), "[Find the Martial Art for You] Tips & pro/amateur guides!", font=_font(FONT_SANS_BOLD, 9), fill=white)
        or_bar = orig_img.getpixel((175, 160))
        draw.rectangle([162, 156, 400, 168], fill=or_bar)
        draw.text((166, 157), "This Week's Streaming Feature!", font=_font(FONT_SANS_BOLD, 9), fill=white)
        or_nt = orig_img.getpixel((175, 178))
        draw.rectangle([162, 174, 300, 185], fill=or_nt)
        draw.text((166, 174), "News & Topics", font=_font(FONT_SANS_BOLD, 9), fill=white)
        # Preserve Jinroku portrait at (166, 192, 224, 266)
        photo = orig_img.crop((166, 192, 224, 266))
        draw.rectangle([160, 184, 514, 364], fill=white)
        img.paste(photo, (166, 192))
        # Translate right-side Spotlight & DDD Channels
        draw.rectangle([518, 174, 608, 185], fill=img.getpixel((525, 178)))
        draw.text((522, 174), "Spotlight", font=_font(FONT_SANS_BOLD, 9), fill=white)
        draw.rectangle([518, 246, 608, 298], fill=white)
        for i, sl in enumerate(["Samarinsa", "Bachi OL", "Visual Kei", "Annyeong!"]):
            draw.text((520, 248 + i * 11), sl, font=_font(FONT_SANS_BOLD, 8), fill=(35, 35, 45, 255))
        draw.rectangle([518, 303, 608, 314], fill=img.getpixel((525, 308)))
        draw.text((522, 303), "DDD Channels", font=_font(FONT_SANS_BOLD, 8), fill=white)
        draw.rectangle([528, 318, 608, 446], fill=img.getpixel((600, 350)))
        for i, ch in enumerate(["People", "Weather", "Sports", "E-Zines", "Computers", "Business", "Mobile", "Journal", "Radio/Video", "Horoscope", "Auctions"]):
            draw.text((532, 320 + i * 11), ch, font=_font(FONT_SANS, 8), fill=(30, 30, 40, 255))

        hl = "Yakuza Boss Found Dead at Home"
        draw.text((228, 188), hl, font=_font(FONT_SANS_BOLD, 14), fill=(18, 42, 220, 255))
        body = (
            "Early yesterday morning, Jinroku Aoshima (63), head of the Aoshima Syndicate, "
            "was found strangled to death at his home by his wife Mariko (25) when she brought "
            "him food after he failed to return from the office.\n"
            "Police believe the murder weapon was a thin wire, which was not found at the scene "
            "and may have been taken by the culprit. A syndicate executive who vanished the night "
            "before the murder is currently wanted for questioning."
        )
        _fit_wrapped_around_photo(
            img, body, x_full=166, x_beside=228, x_right=508, y_start=208, y_photo_bottom=270, y_max=360,
            start_size=11, min_size=8,
        )
        return img

    if fn == "WEB06.MPB":
        # Beyond search engine homepage (keep big "beyond" logo!)
        draw.rectangle([168, 118, 220, 134], fill=white)
        draw.text((170, 120), "English", font=_font(FONT_SANS, 9), fill=(90, 95, 110, 255))
        draw.rectangle([120, 152, 256, 224], fill=white)
        draw.rectangle([156, 158, 214, 172], fill=(225, 225, 230, 255), outline=(140, 140, 150, 255))
        _draw_centered(draw, 185, 160, "Search", _font(FONT_SANS_BOLD, 9), (25, 25, 30, 255))
        _draw_centered(draw, 185, 180, "(o) Web   ( ) Local Pages", _font(FONT_SANS, 8), (40, 40, 45, 255))
        _draw_centered(draw, 185, 198, "About Beyond  -  Help  -  Settings", _font(FONT_SANS, 8), (35, 55, 200, 255))
        return img

    if fn == "WEB07.MPB":
        # Kihara Group orange splash (replace 木原グループ on blue top bar!)
        blue_bar = orig_img.getpixel((200, 62))
        draw.rectangle([220, 56, 336, 70], fill=blue_bar)
        draw.text((228, 57), "Kihara Group", font=_font(FONT_SANS_BOLD, 11), fill=white)
        return img

    if fn == "WEB08.MPB":
        # Antique Music Box Appraisal Association dark splash
        draw.rectangle([18, 80, 344, 112], fill=(24, 24, 34, 255))
        _draw_centered(draw, 180, 86, "Antique Music Box Appraisal Assoc.", _font(FONT_SERIF_BOLD, 16), (225, 225, 235, 255))
        return img

    if fn == "WEB09.MPB":
        # Star Lights Production splash
        bg_c = orig_img.getpixel((40, 72))
        draw.rectangle([80, 66, 286, 86], fill=bg_c)
        _draw_centered(draw, 180, 68, "Star Lights Production", _font(FONT_SANS_BOLD, 15), (45, 45, 55, 255))
        return img

    if fn == "WEB14.MPB":
        # Rotating Confessional (dark gothic splash — keep dragon art, replace red kanji & disclaimer!)
        draw.rectangle([100, 102, 260, 138], fill=(20, 14, 18, 255))
        _draw_outlined(draw, (86, 108), "Rotating Confessional", _font(FONT_SERIF_BOLD, 17), (220, 35, 35, 255), (40, 0, 0, 255))
        draw.rectangle([22, 212, 340, 254], fill=black)
        _draw_centered(draw, 180, 216, "We take no responsibility for any physical or mental harm.", _font(FONT_SANS, 8), (195, 195, 200, 255))
        _draw_centered(draw, 180, 228, "All responsibility lies solely with you, the visitor.", _font(FONT_SANS, 8), (195, 195, 200, 255))
        return img

    if fn == "WEB22.MPB":
        # Entrance to the Labyrinth (keep purple banner texture & dark eye background!)
        banner_c = orig_img.getpixel((82, 82))
        draw.rectangle([76, 82, 284, 128], fill=banner_c)
        _draw_outlined(draw, (80, 92), "Entrance to the Labyrinth", _font(FONT_SERIF_BOLD, 16), (95, 12, 25, 255), (235, 105, 175, 255))
        draw.rectangle([20, 142, 342, 160], fill=black)
        _draw_centered(draw, 180, 144, "A BBS for mysterious cases that shook the world. Please observe etiquette.", _font(FONT_SANS, 8), (225, 220, 45, 255))
        return img

    if fn == "WEB24.MPB":
        # Kamitoba Youth Association Site (orange banner)
        org = orig_img.getpixel((80, 86))
        draw.rectangle([66, 74, 294, 106], fill=org)
        _draw_centered(draw, 180, 82, "Kamitoba Youth Assoc.", _font(FONT_SANS_BOLD, 16), white)
        return img

    # --- General portal/search/BBS pages (WEB02, 03, 10, 11, 11B, 18, 21): clean English page render ---
    if fn == "WEB11.MPB":
        # S-UNIT FAN SITE — keep the 2 idol photos on left (x=30..130, y=90..220), replace JP header/text!
        draw.rectangle([136, 90, 336, 228], fill=white)
        draw.text((142, 96), "This Month's Latest Info", font=_font(FONT_SANS_BOLD, 11), fill=(35, 65, 175, 255))
        draw.text((142, 116), "S-UNIT Official Fan Club News", font=_font(FONT_SANS, 9), fill=(50, 50, 55, 255))
        draw.text((142, 132), "New single & live tour info", font=_font(FONT_SANS, 9), fill=(50, 50, 55, 255))
        draw.text((142, 148), "coming soon! Stay tuned!", font=_font(FONT_SANS, 9), fill=(50, 50, 55, 255))
        return img

    if fn == "WEB11B.MPB":
        # Beyond Search Results page ("Paper knife", 502 hits)
        draw.rectangle([14, 18, 346, 258], fill=white)
        draw.text((22, 22), "beyond Search  |  Web  |  Images  |  Groups", font=_font(FONT_SANS_BOLD, 10), fill=(30, 55, 195, 255))
        draw.line([(18, 38), (342, 38)], fill=(180, 190, 220, 255), width=1)
        body = "\n".join(lines[3:])
        _fit_wrapped_around_photo(
            img, body, x_full=22, x_beside=22, x_right=342, y_start=44, y_photo_bottom=44, y_max=254,
            start_size=9, min_size=7, fill=(25, 25, 35, 255),
        )
        return img

    if fn == "WEB18.MPB":
        # BBS thread listing (blue header bar + white thread list)
        draw.rectangle([16, 42, 344, 254], fill=white)
        hdr_bg = (50, 82, 165, 255)
        draw.rectangle([16, 42, 344, 62], fill=hdr_bg)
        _draw_centered(draw, 180, 46, "B B S   [ TOP / HELP / Thread / New / Admin ]", _font(FONT_SANS_BOLD, 9), white)
        body = "\n".join(lines[2:])
        _fit_wrapped_around_photo(
            img, body, x_full=22, x_beside=22, x_right=340, y_start=68, y_photo_bottom=68, y_max=250,
            start_size=9, min_size=7, fill=(25, 35, 65, 255),
        )
        return img

    if fn == "WEB21.MPB":
        # AIKEN WORLD HP (dog lovers fanpage — keep cute header dog photos!)
        draw.rectangle([28, 128, 336, 252], fill=white)
        body = "\n".join(lines[1:])
        _fit_wrapped_around_photo(
            img, body, x_full=32, x_beside=32, x_right=332, y_start=132, y_photo_bottom=132, y_max=248,
            start_size=8, min_size=7, fill=(45, 35, 25, 255),
        )
        return img

    # WEB02, WEB03, WEB10 (general portal homepages — clean crisp English directory layout!)
    draw.rectangle([14, 18, 346, 256], fill=white)
    hdr_col = (210, 110, 35, 255) if fn == "WEB02.MPB" else ((45, 85, 175, 255) if fn == "WEB03.MPB" else (165, 45, 65, 255))
    draw.rectangle([14, 18, 346, 40], fill=hdr_col)
    draw.text((22, 23), pg["title"][:48], font=_font(FONT_SANS_BOLD, 11), fill=white)
    body = "\n".join(lines[:22])
    _fit_wrapped_around_photo(
        img, body, x_full=20, x_beside=20, x_right=342, y_start=46, y_photo_bottom=46, y_max=252,
        start_size=8, min_size=7, fill=(28, 28, 35, 255),
    )
    return img


# ---------------------------------------------------------------------------
# Master Entrypoint
# ---------------------------------------------------------------------------

def patch_all_web_news(orig_dat_path: str) -> Dict[str, bytes]:
    """Patch all 27 NPAST, 30 NTOP, 57 SN0WEB/SN1WEB snapshots, and 27 WEB pages (141 MPBs total)."""
    tl = _load_tl()
    news_tl = tl["news"]
    web_tl = tl["web"]

    idx = {e.name.upper(): e.name for e in pspfs.read_index(orig_dat_path)}
    repls: Dict[str, bytes] = {}

    npast_names = sorted(k for k in idx if re.match(r"^NPAST\d+\.MPB$", k))
    ntop_names = sorted(k for k in idx if re.match(r"^NTOP.*\.MPB$", k))
    sn0_names = sorted(k for k in idx if re.match(r"^SN0WEB_\d+_[A-Z]\.MPB$", k))
    sn1_names = sorted(k for k in idx if re.match(r"^SN1WEB_\d+_[A-Z]\.MPB$", k))

    assert len(npast_names) == len(sn0_names) == 27
    assert len(ntop_names) == len(sn1_names) == 30

    # 1. Patch all 27 NPAST + 27 matching SN0WEB zoomed snapshots
    for np_fn, sn_fn in zip(npast_names, sn0_names):
        orig_np = pspfs.read_file(orig_dat_path, idx[np_fn])
        patched_np_img = render_npast(mpb.decode_mpb(orig_np), news_tl[np_fn])
        repls[idx[np_fn]] = mpb.encode_mpb(patched_np_img, orig_np, compress=True)

        orig_sn = pspfs.read_file(orig_dat_path, idx[sn_fn])
        patched_sn_img = render_sn_snapshot(mpb.decode_mpb(orig_sn), patched_np_img, is_npast=True)
        repls[idx[sn_fn]] = mpb.encode_mpb(patched_sn_img, orig_sn, compress=True)

    # 2. Patch all 30 NTOP + 30 matching SN1WEB zoomed snapshots
    for nt_fn, sn_fn in zip(ntop_names, sn1_names):
        orig_nt = pspfs.read_file(orig_dat_path, idx[nt_fn])
        patched_nt_img = render_ntop(mpb.decode_mpb(orig_nt), news_tl[nt_fn])
        repls[idx[nt_fn]] = mpb.encode_mpb(patched_nt_img, orig_nt, compress=True)

        orig_sn = pspfs.read_file(orig_dat_path, idx[sn_fn])
        patched_sn_img = render_sn_snapshot(mpb.decode_mpb(orig_sn), patched_nt_img, is_npast=False)
        repls[idx[sn_fn]] = mpb.encode_mpb(patched_sn_img, orig_sn, compress=True)

    # 3. Patch all 27 translated WEB pages
    for wfn, pg in sorted(web_tl.items()):
        if wfn not in idx:
            continue
        orig_w = pspfs.read_file(orig_dat_path, idx[wfn])
        patched_w_img = render_web_page(wfn, mpb.decode_mpb(orig_w), pg)
        repls[idx[wfn]] = mpb.encode_mpb(patched_w_img, orig_w, compress=True)

    return repls


if __name__ == "__main__":
    dat = os.path.join(BASE_DIR, "extracted/PSP_GAME/USRDIR/DATA.DAT")
    out = patch_all_web_news(dat)
    orig_idx = {e.name.upper(): e.size for e in pspfs.read_index(dat)}
    tot_orig = sum(orig_idx[k.upper()] for k in out)
    tot_new = sum(len(v) for v in out.values())
    print(f"Patched {len(out)} web/news/snapshot MPBs: orig={tot_orig/1024:.1f}KB -> new={tot_new/1024:.1f}KB (delta={(tot_new-tot_orig)/1024:+.1f}KB)")
