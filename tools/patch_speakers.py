"""Patch speaker name tables in S1_DEF.TOB..S8_DEF.TOB and S_DEF.TOB strictly in-place."""

import json
import os
import struct
from typing import Dict, Set

PROFILES_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "profiles.json")
MAILS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mails.json")


def _load_profile_map() -> Dict[str, str]:
    if not os.path.exists(PROFILES_PATH):
        return {}
    with open(PROFILES_PATH, "r", encoding="utf-8") as f:
        return {it["jp"]: it["en"] for it in json.load(f) if it.get("en")}


def _load_mail_map() -> Dict[str, str]:
    if not os.path.exists(MAILS_PATH):
        return {}
    with open(MAILS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


COMMAND_VERBS: Dict[str, str] = {
    "移動": "Move",
    "話す": "Talk",
    "聞く": "Ask",
    "調べる": "Check",
    "使う": "Use",
    "見る": "Look",
    "そのほか": "Other",
    "メモ": "Memo",
    "システム": "System",
}

XOR_KEY = 0xDA
SPEAKER_TABLE_OFF = 0x2010

SPEAKER_NAMES: Dict[int, str] = {
    1: "Kyosuke",
    2: "Kyoka",
    3: "Narumi",
    4: "Himuro",
    5: "Morikawa",
    6: "Kyuzo",
    7: "Teppei",
    8: "Nanako",
    9: "Bartender",
    10: "Koki",
    11: "Risa",
    12: "Shizuka",
    13: "Helsing",
    14: "Jun",
    15: "Koji",
    16: "Ryoichi",
    17: "Mitsuru",
    18: "Kazue",
    19: "Tadokoro",
    20: "Yuki",
    21: "Ezaki",
    22: "Chiyoko",
    23: "Gozo",
    24: "Old Man",
    25: "Masked Man",
    26: "Butler",
    27: "Lawyer",
    28: "Reporter A",
    29: "Reporter B",
    30: "AD",
    31: "Yui",
    32: "Asuka",
    33: "Kameyama",
    34: "Kanai",
    35: "Tomino",
    36: "Sanae",
    37: "Tachibana",
    38: "Nagai",
    39: "Yuriko",
    40: "Jindo",
    41: "Stagehand",
    42: "Shinya",
    43: "Shopkeeper",
    44: "KT",
    45: "SAKU",
    46: "Takeshi",
    47: "Kurato",
    48: "Liangxue",
    49: "Isayama",
    50: "Shisho",
    51: "Emy",
    52: "Sammy",
    53: "Taka",
    54: "Eiji",
    55: "Hiroya",
    56: "Zhang",
    57: "Shibata",
    58: "Ryota",
    59: "Secretary",
    60: "Yakuza",
    61: "Suit",
    62: "Mafioso",
    63: "Madoka",
    64: "Lizzie",
    65: "Suhara",
    66: "Kanade",
    67: "Okiyama",
    68: "Tatara",
    69: "Ikebe",
    70: "Kono",
    71: "Wakabayashi",
    72: "Sato",
    73: "Wada",
    74: "Yamauchi",
    75: "Nagata",
    76: "Patient",
    77: "Janitor",
    78: "Nurse",
    80: "Director",
    81: "Head Nurse",
    82: "Doctor",
    83: "Principal",
    84: "Student A",
    85: "Student B",
    86: "Student C",
    87: "Patient A",
    88: "Patient B",
    89: "Nakaya",
    90: "Old Guy",
    91: "Mutsumi",
    92: "Satsuki",
    93: "Kakei",
    94: "Uno",
    95: "Seiji",
    96: "Shozawa",
    97: "Shoji",
    98: "Sandy",
    99: "Shiotake",
    100: "Barnett",
    101: "Staff",
    102: "???",
    103: "Man",
    104: "Woman",
    105: "Boy",
    106: "Girl",
    107: "Man's Voice",
    108: "Woman's Voice",
    109: "Young Man",
    110: "Customer",
    111: "Everyone",
    112: "Phone",
    113: "Caller",
    114: "Clerk",
    115: "Text",
    116: "Officer",
    117: "TV",
    118: "Cat",
    119: "Voice",
    120: "Man A",
    121: "Man B",
    122: "Woman A",
    123: "Woman B",
    124: "Woman C",
    125: "Girl A",
    126: "Girl B",
    127: "Worker",
    128: "Clerk",
    129: "Newscaster",
    130: "Guy A",
    131: "Guy B",
    132: "Guy C",
    133: "Wife A",
    134: "Wife B",
    135: "Guard",
    136: "Contractor",
    137: "Employee",
    138: "Delivery",
    139: "Part-Timer",
    140: "Punk A",
    141: "Punk B",
    142: "Punk C",
    143: "Shadow",
    144: "Detective",
    145: "Pizza Guy",
    146: "Announcer",
    147: "Manager",
    148: "Celebrity",
    149: "TV Audio",
    150: "Policewoman",
    151: "Mystery Voice",
    152: "OL",
    153: "Old Woman",
    154: "Piyo",
    155: "Nishinomiya",
}


def patch_def_tob(data: bytes, priority_ids: Set[int] | None = None) -> bytes:
    """Pack translated speaker names strictly within the original speaker string block."""
    buf = bytearray(data)
    txt_off = struct.unpack("<I", buf[16:20])[0]
    pool = bytearray(b ^ XOR_KEY for b in buf[txt_off:])

    # Find exact [min_off .. max_end] span of the original speaker strings
    spans = []
    for idx in range(1, 200):
        off = SPEAKER_TABLE_OFF + idx * 12
        if off + 12 > txt_off:
            break
        str_off, unk, _ = struct.unpack("<3I", buf[off : off + 12])
        if unk != 0 or str_off == 0 or str_off >= len(pool):
            continue
        z = pool.find(b"\x00", str_off)
        if z != -1:
            spans.append((idx, str_off, z + 1))

    block_start = min(s[1] for s in spans)
    block_end = max(s[2] for s in spans)

    # Prioritize episode-specific speakers first so they always fit
    ordered = sorted(
        spans,
        key=lambda s: (0 if (priority_ids and s[0] in priority_ids) else 1, s[0]),
    )

    cur = block_start
    dedup: Dict[str, int] = {}
    for idx, _, _ in ordered:
        name = SPEAKER_NAMES.get(idx)
        if not name:
            continue
        if name in dedup:
            struct.pack_into("<I", buf, SPEAKER_TABLE_OFF + idx * 12, dedup[name])
            continue
        raw = name.encode("shift_jis") + b"\x00"
        if cur + len(raw) <= block_end:
            pool[cur : cur + len(raw)] = raw
            struct.pack_into("<I", buf, SPEAKER_TABLE_OFF + idx * 12, cur)
            dedup[name] = cur
            cur += len(raw)

    # Zero-fill any leftover bytes in the speaker block and re-XOR
    if cur < block_end:
        pool[cur:block_end] = b"\x00" * (block_end - cur)

    # Patch the 9 investigation submenu command headers (移動/話す/聞く/調べる/使う/見る/そのほか/メモ/システム)
    # strictly in-place right after the speaker block.
    cmd_marker = "移動".encode("cp932") + b"\x00" + "話す".encode("cp932") + b"\x00"
    cmd_pos = pool.find(cmd_marker, block_end)
    if cmd_pos != -1:
        p = cmd_pos
        for _ in range(len(COMMAND_VERBS)):
            z = pool.find(b"\x00", p)
            if z == -1:
                break
            jp_cmd = pool[p:z].decode("cp932", errors="replace")
            en_cmd = COMMAND_VERBS.get(jp_cmd)
            if en_cmd:
                en_b = en_cmd.encode("cp932")
                if len(en_b) <= (z - p):
                    pool[p:z] = en_b.ljust(z - p, b"\x00")
            p = z + 1

    # Patch in-game email subjects & senders strictly in-place inside the mail pool block
    # (between the last .vag SE filename and the location table "中に入る").
    mail_map = _load_mail_map()
    loc_marker = "中に入る".encode("cp932")
    loc_start = pool.rfind(loc_marker)
    if mail_map and loc_start != -1:
        vag_idx = pool.rfind(b".vag\x00", 0, loc_start)
        if vag_idx != -1:
            mail_start = vag_idx + 5
            mail_end = loc_start
            mail_spans = []
            p = mail_start
            while p < mail_end:
                z = pool.find(b"\x00", p)
                if z == -1 or z >= mail_end:
                    break
                if z > p:
                    mail_spans.append((p, pool[p:z].decode("cp932", errors="replace")))
                p = z + 1

            mail_ptr_map: Dict[int, int] = {}
            mcur = mail_start
            for old_off, jp_s in mail_spans:
                en_s = mail_map.get(jp_s, jp_s)
                raw = en_s.encode("cp932", errors="replace") + b"\x00"
                if mcur + len(raw) > mail_end:
                    raise ValueError(
                        f"Mail block overflow at {jp_s!r} -> {en_s!r} ({mcur + len(raw)} > {mail_end})"
                    )
                pool[mcur : mcur + len(raw)] = raw
                mail_ptr_map[old_off] = mcur
                mcur += len(raw)
            if mcur < mail_end:
                pool[mcur:mail_end] = b"\x00" * (mail_end - mcur)

            for ptr_off in range(0x30, txt_off - 3, 4):
                val = struct.unpack_from("<I", buf, ptr_off)[0]
                if val in mail_ptr_map:
                    struct.pack_into("<I", buf, ptr_off, mail_ptr_map[val])

    # Also patch location/move-menu strings strictly in-place at the end of pool
    if loc_start != -1:
        loc_end = len(pool)
        loc_spans = []
        p = loc_start
        while p < loc_end:
            z = pool.find(b"\x00", p)
            if z == -1:
                break
            if z > p:
                loc_spans.append((p, pool[p:z].decode("cp932", errors="replace")))
            p = z + 1

        loc_map: Dict[int, int] = {}
        lcur = loc_start
        for old_off, jp_loc in loc_spans:
            en_loc = LOCATION_NAMES.get(jp_loc, jp_loc)
            raw = en_loc.encode("cp932", errors="replace") + b"\x00"
            if lcur + len(raw) <= loc_end:
                pool[lcur : lcur + len(raw)] = raw
                loc_map[old_off] = lcur
                lcur += len(raw)
        if lcur < loc_end:
            pool[lcur:loc_end] = b"\x00" * (loc_end - lcur)

        # Update all uint32 pointers in [0x30 .. txt_off) that point into [loc_start .. loc_end)
        for ptr_off in range(0x30, txt_off - 3, 4):
            val = struct.unpack_from("<I", buf, ptr_off)[0]
            if val in loc_map:
                struct.pack_into("<I", buf, ptr_off, loc_map[val])

    # Also patch ALL character profile strings strictly in-place (preserving exact byte slots)
    prof_map = _load_profile_map()
    if prof_map:
        pos = 0
        while pos < len(pool):
            z = pool.find(b"\x00", pos)
            if z == -1:
                break
            raw = pool[pos:z]
            if raw:
                jp_s = raw.decode("cp932", errors="replace")
                en_s = prof_map.get(jp_s)
                if en_s:
                    en_b = en_s.encode("cp932", errors="replace")
                    if len(en_b) <= len(raw):
                        pool[pos:z] = en_b.ljust(len(raw), b"\x00")
            pos = z + 1

    buf[txt_off:] = bytes(b ^ XOR_KEY for b in pool)
    return bytes(buf)


LOCATION_NAMES: Dict[str, str] = {
    "inイベント会場": "In Event Venue",
    "inサイバリア": "In Cyberia",
    "inスピリット": "In Spirit",
    "inセクンドゥム": "In Secundum",
    "inハードラック": "In Hard Luck",
    "inメロディマート": "In Melody Mart",
    "in友凛病院": "In Yurin Hosp.",
    "in昭沢宅": "In Shozawa Home",
    "in柏木邸": "In Kashiwagi Res.",
    "in空倉庫": "In Warehouse",
    "in自宅": "At Home",
    "in諏訪法律事務所": "In Suwa Law",
    "in質屋阿舘": "In Adachi Pawn",
    "in遠羽警察署": "In Toba Police",
    "in鳴海探偵事務所": "In Narumi Agency",
    "とおば東通り": "Toba East St.",
    "まどかの病室": "Madoka's Room",
    "イベント会場": "Event Venue",
    "グランパレス江榮": "Grand Palace Koei",
    "サイバリア": "Cyberia",
    "サイバリア_無人": "Cyberia (Empty)",
    "スターライツビル": "Starlights Bldg",
    "スターライツビル前": "Starlights Front",
    "スピリット": "Spirit",
    "スピリット_無人": "Spirit (Empty)",
    "セクンドゥム": "Secundum",
    "セクンドゥム_無人": "Secundum (Empty)",
    "テレビ局": "TV Station",
    "ドブ川": "Drainage Canal",
    "ナースステーション": "Nurse Station",
    "ハードラック": "Hard Luck",
    "ビジネスパーク": "Business Park",
    "メロディマート": "Melody Mart",
    "リビング": "Living Room",
    "リューヌ": "Lune",
    "上遠羽": "Kamitoba",
    "上遠羽山麓": "Mt. Kamitoba",
    "中に入る": "Go Inside",
    "中庭": "Courtyard",
    "乗る": "Board",
    "事務所": "Office",
    "会議室": "Meeting Room",
    "使用人控室": "Servants' Room",
    "充自室": "Mitsuru's Room",
    "入り口": "Entrance",
    "剛三書斎": "Gozo's Study",
    "友凛学園": "Yurin Academy",
    "友凛病院": "Yurin Hospital",
    "受付": "Reception",
    "受付ロビー": "Main Lobby",
    "和江自室": "Kazue's Room",
    "哲平の病室": "Teppei's Room",
    "唯の部屋": "Yui's Room",
    "喫煙室": "Smoking Room",
    "執事室": "Butler's Room",
    "売店": "Gift Shop",
    "外来廊下": "Clinic Hall",
    "天狗橋": "Tengu Bridge",
    "奥": "Back Room",
    "客室": "Guest Room",
    "屋上": "Rooftop",
    "屋上階段踊り場": "Roof Landing",
    "帰る": "Go Back",
    "廃工場": "Old Factory",
    "待合室": "Waiting Room",
    "応接間": "Parlor",
    "手術センター": "Surgery Center",
    "手術室": "Operating Room",
    "数見交差点派出所": "Kazumi Police Box",
    "明日香の部屋": "Asuka's Room",
    "昭沢宅": "Shozawa House",
    "木原邸": "Kihara Residence",
    "東公園": "East Park",
    "枕ヶ碕": "Makuragasaki",
    "柏木邸": "Kashiwagi Res.",
    "柏木邸_無人": "Kashiwagi (Empty)",
    "浩司自室": "Koji's Room",
    "潤自室": "Jun's Room",
    "物置": "Storage Room",
    "玄関前": "Front Door",
    "病院_無人": "Hospital (Empty)",
    "空倉庫": "Empty Warehouse",
    "繁華街_無人": "Downtown (Empty)",
    "美幸の部屋": "Miyuki's Room",
    "自宅": "Home",
    "良一自室": "Ryoichi's Room",
    "葉積町": "Hazumi Town",
    "裏庭": "Backyard",
    "諏訪法律事務所": "Suwa Law Office",
    "質屋阿舘": "Adachi Pawnshop",
    "転落現場": "Fall Site",
    "遠羽タクシー": "Toba Taxi",
    "遠羽埠頭": "Toba Pier",
    "遠羽浜海岸線": "Toba Coastline",
    "遠羽警察署": "Toba Police HQ",
    "防空壕跡": "Air-Raid Shelter",
    "降りる": "Get Off",
    "院長室": "Director's Room",
    "階段": "Stairs",
    "離れ": "Annex",
    "食堂": "Dining Room",
    "駐車場": "Parking Lot",
    "鳴海探偵事務所": "Narumi Agency",
    "鳴海探偵事務所_無人": "Narumi (Empty)",
    "１→２Ｆ階段踊り場": "1F-2F Landing",
    "１階中央廊下": "1F Center Hall",
    "１階旧館通路跡": "1F Old Wing",
    "１Ｆ": "1F",
    "１Ｆエレベーター前": "1F Elevator",
    "１Ｆホール": "1F Hall",
    "１Ｆ廊下": "1F Corridor",
    "１Ｆ東廊下": "1F East Hall",
    "１Ｆ西廊下": "1F West Hall",
    "２→３Ｆ階段踊り場": "2F-3F Landing",
    "２階中央廊下": "2F Center Hall",
    "２階旧館通路跡": "2F Old Wing",
    "２Ｆ": "2F",
    "２Ｆエレベーター前": "2F Elevator",
    "２Ｆホール": "2F Hall",
    "２Ｆ廊下": "2F Corridor",
    "２Ｆ東廊下": "2F East Hall",
    "２Ｆ西廊下": "2F West Hall",
    "３→４Ｆ階段踊り場": "3F-4F Landing",
    "３階廊下": "3F Corridor",
    "３０１号室": "Room 301",
    "３０２号室": "Room 302",
    "３０３号室": "Room 303",
    "３Ｆ": "3F",
    "３Ｆエレベーター前": "3F Elevator",
    "３Ｆホール": "3F Hall",
    "３Ｆ廊下": "3F Corridor",
    "３Ｆ東廊下": "3F East Hall",
    "３Ｆ西廊下": "3F West Hall",
    "４→５Ｆ階段踊り場": "4F-5F Landing",
    "４階廊下": "4F Corridor",
    "４階旧館通路跡": "4F Old Wing",
    "４０１号室": "Room 401",
    "４０２号室": "Room 402",
    "４０３号室": "Room 403",
    "４Ｆ": "4F",
    "４Ｆエレベーター前": "4F Elevator",
    "４Ｆ廊下": "4F Corridor",
    "５→６Ｆ階段踊り場": "5F-6F Landing",
    "５０１号室": "Room 501",
    "５０２号室": "Room 502",
    "５０３号室": "Room 503",
    "５Ｆ": "5F",
    "５Ｆエレベーター前": "5F Elevator",
    "５Ｆ廊下": "5F Corridor",
    "６→７Ｆ階段踊り場": "6F-7F Landing",
    "６０１号室": "Room 601",
    "６０２号室": "Room 602",
    "６０３号室": "Room 603",
    "６Ｆ": "6F",
    "６Ｆエレベーター前": "6F Elevator",
    "６Ｆ廊下": "6F Corridor",
    "７Ｆ": "7F",
    "７Ｆエレベーター前": "7F Elevator",
    "７Ｆ廊下": "7F Corridor",
}
