"""In-place string patcher for decrypted NPJH50689_EBOOT.BIN."""

import os
from typing import List, Tuple

# (offset, encoding, original_text, english_text)
# Each english_text encoded in `encoding` MUST be <= len(original_text.encode(encoding)).
EBOOT_PATCHES: List[Tuple[int, str, str, str]] = [
    # System Data Save/Load prompts (Shift-JIS)
    (0x71C6C, "shift_jis", "このゲームのシステムデータを作成するには", "To create system data for this game,"),
    (0x71C98, "shift_jis", "%dKB以上の空きのある記録メディアが必要です。", "%dKB of free space is required."),
    (0x71CC8, "shift_jis", "システムデータを作成しますか？", "Create system data?"),
    (0x71CE8, "shift_jis", "%dKB以上の空きのある記録メディアが", "At least %dKB of free space is"),
    (0x71D0C, "shift_jis", "必要です。システムデータを作成しますか？", "needed. Create system data?"),
    (0x71D38, "shift_jis", "システムデータを作成しないでゲームを始めますか？", "Start the game without creating system data?"),
    (0x71D6C, "shift_jis", "記録メディアのチェック中です。", "Checking storage media..."),
    (0x71D8C, "shift_jis", "記録メディアを抜かないでください。", "Do not remove storage media."),
    (0x71DB0, "shift_jis", "システムデータのセーブ中です。", "Saving system data..."),
    (0x71DD0, "shift_jis", "システムデータを作成中です。", "Creating system data..."),
    (0x71DF0, "shift_jis", "記録メディアが差し込まれていません。", "No storage media inserted."),
    (0x71F40, "shift_jis", "記録メディアが抜かれたためシステムセーブを", "Storage media was removed, so system"),
    (0x71F6C, "shift_jis", "中断しました。このまま終了しますか？", "save was canceled. Quit anyway?"),
    (0x71F94, "shift_jis", "システムデータを使用せずにゲームを始めますか？", "Start without using system data?"),
    (0x71FC4, "shift_jis", "記録メディアの空き容量が不足しています。", "Not enough free space on media."),
    (0x71FF0, "shift_jis", "このゲームのシステムデータをセーブするには", "Saving system data for this game"),
    (0x7201C, "shift_jis", "空き容量が%dKB以上必要です。", "requires at least %dKB free."),
    (0x7203C, "shift_jis", "スリープに遷移したためシステムセーブを", "Entered sleep mode, so system save"),
    (0x72064, "shift_jis", "システムデータのセーブができませんでした。", "Could not save system data."),
    (0x72090, "shift_jis", "セーブをしないまま終了しますか？", "Quit without saving?"),
    (0x720B4, "shift_jis", "システムデータの作成ができませんでした。", "Could not create system data."),
    (0x720E0, "shift_jis", "作成しないでセーブを終了しますか？", "Exit save without creating?"),
    (0x72104, "shift_jis", "作成しないでゲームを始めますか？", "Start without creating?"),
    (0x72128, "shift_jis", "システムデータの読み込みが完了しました。", "System data loaded."),
    (0x72154, "shift_jis", "システムデータのセーブが完了しました。", "System data saved."),
    (0x7217C, "shift_jis", "システムデータを作成しました。", "System data created."),
    # Episode titles (Shift-JIS)
    (0x71E40, "shift_jis", "鳴ラナイオルゴール", "Silent Music Box"),
    (0x71E54, "shift_jis", "赤イカメオ", "Red Cameo"),
    (0x71E60, "shift_jis", "託サレタペーパーナイフ", "Entrusted Paper Knife"),
    (0x71E78, "shift_jis", "傷ツイタテディベア", "Scarred Teddy Bear"),
    (0x71E8C, "shift_jis", "迷イノ懐中時計", "Lost Watch"),
    (0x71E9C, "shift_jis", "追憶ノペンダント", "Memory Pendant"),
    (0x71EB0, "shift_jis", "鳴らないオルゴール", "Silent Music Box"),
    (0x71EC4, "shift_jis", "赤いカメオ", "Red Cameo"),
    (0x71ED0, "shift_jis", "託されたペーパーナイフ", "Entrusted Paper Knife"),
    (0x71EE8, "shift_jis", "傷ついたテディベア", "Scarred Teddy Bear"),
    (0x71EFC, "shift_jis", "迷いの懐中時計", "Lost Watch"),
    (0x71F0C, "shift_jis", "追憶のペンダント", "Memory Pendant"),
    (0x71F20, "shift_jis", "%s\nプレイ時間：%02d:%02d:%02d\n", "%s\nPlay Time: %02d:%02d:%02d\n"),
    # Data Install prompts (Shift-JIS)
    (0x73868, "shift_jis", "インストールデータをロードできませんでした。\nインストール機能を無効にしディスクから読み込みます。", "Failed to load install data.\nDisabling install; reading from disc."),
    (0x738CC, "shift_jis", "インストールデータを検出しました。\nインストール機能を有効にしました。", "Install data detected.\nData Install enabled."),
    (0x73E4C, "shift_jis", "インストールデータ", "Install Data"),
    (0x73E60, "shift_jis", "「MISSINGPARTS the TANTEI stories Complete」のインストールデータです。", "Install data for MISSINGPARTS the TANTEI stories Complete."),
    (0x73EF4, "shift_jis", "記録メディアが差し込まれていません。", "No storage media inserted."),
    (0x73F1C, "shift_jis", "インストールデータがすでに存在しております。\nインストールを行うには元のデータを削除します。\nよろしいですか？", "Install data already exists.\nDelete existing data to reinstall?"),
    (0x73F8C, "shift_jis", "スリープモードに移行したため、インストール処理を中断しました。", "Install canceled due to sleep mode."),
    (0x73FCC, "shift_jis", "インストールは完了しました。", "Installation complete."),
    # Episode & Extras unlock notifications (Shift-JIS)
    (0x74414, "shift_jis", "「第２話\u3000赤いカメオ」", '"Ep. 2: Red Cameo"'),
    (0x7442C, "shift_jis", "「第３話\u3000託されたペーパーナイフ」", '"Ep. 3: Entrusted Paper Knife"'),
    (0x74450, "shift_jis", "「第４話\u3000傷ついたテディベア」", '"Ep. 4: Scarred Teddy Bear"'),
    (0x74470, "shift_jis", "「第５話\u3000迷いの懐中電灯」", '"Ep. 5: Lost Pocket Watch"'),
    (0x7448C, "shift_jis", "「第６話\u3000追憶のペンダント」", '"Ep. 6: Memory Pendant"'),
    (0x744AC, "shift_jis", "「番外編 Nothing Parts」", '"Extra: Nothing Parts"'),
    (0x744C8, "shift_jis", "「番外編 Extra Parts」", '"Extra: Extra Parts"'),
    (0x744E0, "shift_jis", "「捜査記録」", '"Case Files"'),
    (0x744F0, "shift_jis", "「ジュークボックス」", '"Jukebox"'),
    (0x74508, "shift_jis", "ストーリー%s", "Story: %s"),
    (0x74518, "shift_jis", "が選択できるようになりました。", " is now selectable."),
    (0x74538, "shift_jis", "おまけ%s", "Extra:%s"),
    (0x74544, "shift_jis", "が追加されました。", " has been added."),
    # Unread mail prompt & in-game menu/mail/dialog UI labels (Shift-JIS)
    (0x74668, "shift_jis", "（Ｎｏｔｈｉｎｇ）", "(Nothing)"),
    (0x746AC, "shift_jis", "まだ見ていないメールがある。", "I still have unread mail."),
    (0x746CC, "shift_jis", "とりあえず全部見ないとな・・・", "I should read them all first."),
    (0x748D8, "shift_jis", "はい", "Yes"),
    (0x748E0, "shift_jis", "いいえ", "No"),
    (0x74914, "shift_jis", "〈戻ﾙ〉", "<Back>"),
    (0x7491C, "shift_jis", "中ﾆ入ﾙ", "Enter"),
    (0x7492C, "shift_jis", "送信者：%s", "From: %s"),
    (0x74938, "shift_jis", "件名：%s", "Subj: %s"),
    (0x74944, "shift_jis", "中に入る", "Go In"),
    # Quit / Save / Cancel dialog & debug labels (Shift-JIS)
    (0x771AC, "shift_jis", "終了", "Quit"),
    (0x771B4, "shift_jis", "セーブ", "Save"),
    (0x771BC, "shift_jis", "キャンセル", "Cancel"),
    (0x771C8, "shift_jis", "ゲームを終了してタイトル画面に戻りますか？", "Quit the game and return to Title?"),
    (0x77268, "shift_jis", "変数", "Var"),
    (0x77270, "shift_jis", "フラグ", "Flag"),
    (0x77278, "cp932", "%s %3d:%3d(%d～%d)", "%s %3d:%3d(%d-%d)"),
    (0x7728C, "shift_jis", "※\u3000←→：値変更\u3000\u3000Ａ：決定\u3000＿＿＿＿＿＿＿＿＿＿＿＿＿", "* L/R: Change Value   A: Confirm"),
    (0x772DC, "shift_jis", "（セーブされていません）", "(Not Saved)"),
    (0x77324, "shift_jis", "←→ファイル選択\u3000\u3000↑↓シーン選択＿＿＿＿＿＿＿_＿＿", "L/R: Select File   U/D: Select Scene"),
    # Jukebox track titles (Shift-JIS)
    (0x76B68, "shift_jis", "福音を君に", "Glad News"),
    (0x76BF8, "shift_jis", "麗しき湖畔の城", "Lakeside Manor"),
    (0x76C34, "shift_jis", "たじろぎの密室", "Locked Room"),
    (0x76C78, "shift_jis", "愁いはいつも突然", "Sudden Sorrow"),
    (0x76CB4, "shift_jis", "遠すぎた声", "Far Voice"),
    (0x76CCC, "shift_jis", "陽だまり", "Sunbeam"),
    (0x76D10, "shift_jis", "心地よく秘密めいた場所", "A Cozy Secret Place"),
    (0x76D6C, "shift_jis", "明日から始めよう", "Start Tomorrow"),
    (0x76D8C, "shift_jis", "真犯人への挑戦", "True Culprit"),
    (0x76DA8, "shift_jis", "白い家の子供", "White House"),
    (0x76DC4, "shift_jis", "嘲笑\n -The challenge to a reader-", "Mockery\n -Challenge to Reader-"),
    (0x76DF4, "shift_jis", "迷走の死角", "Blind Spot"),
    (0x76E28, "shift_jis", "ためらいの向こう岸", "Beyond Hesitation"),
    (0x76E60, "shift_jis", "胸いっぱいのDEAR", "Heartful DEAR"),
    (0x76E80, "shift_jis", "雪の音色", "Snowtone"),
    (0x76E98, "shift_jis", "緋色の喪失", "Red Loss"),
    (0x76EB0, "shift_jis", "永いお別れ", "Long Bye"),
    (0x76F04, "shift_jis", "罪と罠と罰", "Sin & Trap"),
    (0x76F1C, "shift_jis", "強がりな孤独", "Brave Loner"),
    (0x76FF4, "shift_jis", "かくも気高き斜陽", "Noble Sunset"),
    (0x77014, "shift_jis", "惑いの途中", "In Doubt"),
    (0x7702C, "shift_jis", "明日から始めよう\n -midi version-", "Start Tomorrow\n -midi version-"),
    (0x7705C, "shift_jis", "明日から始めよう\n -piano version-", "Start Tomorrow\n -piano version-"),
    (0x7708C, "shift_jis", "迷い子\n -In the white house-", "Lost\n -In the white house-"),
    (0x770B8, "shift_jis", "宴\n -Shanghai like-", "Feast\n -Shanghai-"),
    (0x77108, "shift_jis", "天下人、翔る！", "Ruler Soars!"),
    (0x7714C, "shift_jis", "君だけのPROMISE", "Your PROMISE"),
    # PSP Savedata Utility strings (UTF-8)
    (0x722C8, "utf-8", "ミッシングパーツ", "Missing Parts"),
    (0x72300, "utf-8", "システムデータ", "System Data"),
    (0x72318, "utf-8", "プレイデータ", "Play Data"),
    (0x7232C, "utf-8", "日目", " Day"),
    (0x72334, "utf-8", "日曜日", "Sunday"),
    (0x72340, "utf-8", "月曜日", "Monday"),
    (0x7234C, "utf-8", "火曜日", "Tuesday"),
    (0x72358, "utf-8", "水曜日", "Wednesday"),
    (0x72364, "utf-8", "木曜日", "Thursday"),
    (0x72370, "utf-8", "金曜日", "Friday"),
    (0x7237C, "utf-8", "土曜日", "Saturday"),
    (0x7238C, "utf-8", "朝", "AM"),
    (0x72390, "utf-8", "昼", "Day"),
    (0x72394, "utf-8", "夕", "Eve"),
    (0x72398, "utf-8", "夜", "PM"),
    (0x7239C, "utf-8", "プロローグ", "Prologue"),
    (0x723AC, "utf-8", "定例ミーティング日", "Regular Meeting"),
    (0x723C8, "utf-8", "最終ミーティング日", "Final Meeting"),
    (0x723E4, "utf-8", "休日", "DayOff"),
    (0x723EC, "utf-8", "パーティー", "Party"),
    (0x723FC, "utf-8", "エンディング", "Ending"),
    (0x72410, "utf-8", "オプション設定、イベント既読情報、ＣＧの取得状況などのデータが保存されております。", "Stores options, read text progress, and CG gallery unlocks."),
    (0x7248C, "utf-8", "プレイ時間", "Play Time"),
    (0x724FC, "utf-8", "システムデータ", "System Data"),
    (0x72514, "utf-8", "プレイデータ", "Play Data"),
    (0x72624, "utf-8", "プレイ時間：", "Play Time: "),
    (0x72638, "utf-8", "時間", "h "),
    (0x72644, "utf-8", "分", "m "),
    (0x72648, "utf-8", "秒", "s"),
    (0x7264C, "utf-8", "オプション設定、イベント既読情報などのデータが保存されています。", "Stores options and read text progress data."),
    (0x726AD, "utf-8", "システムデータが見つかりません。\u3000\u3000\u3000\u3000\u3000\u3000\u3000\u3000システムデータを新規に作成しますか？", "No System Data found. Create new System Data?"),
    (0x728AD, "utf-8", "既にインストールデータが存在します。                上書きしてデータインストールを実行しますか？", "Install data already exists. Overwrite and run Data Install?"),
    (0x72AAD, "utf-8", "インストールデータの読み込みに失敗しました。\u3000\u3000ＵＭＤ™のみからロードを行い、データインストールの機能をＯＦＦにします。", "Failed to load install data. Loading from disc only; Data Install disabled."),
    (0x72CAD, "utf-8", "エラーが発生しました、データインストールを中断します。", "An error occurred. Aborting Data Install."),
    (0x72EAD, "utf-8", "記録メディアの空き容量が不足しています。このゲームのデータをセーブするには空き容量が512KB以上必要です。", "Not enough free space on storage media. At least 512KB is required to save."),
    (0x730AD, "utf-8", "システムデータのセーブ処理に失敗しました。", "Failed to save System Data."),
    (0x732AD, "utf-8", "メモリースティック™が入っていません。", "No Memory Stick inserted."),
    (0x734AD, "utf-8", "メモリースティック™が抜かれました。", "Memory Stick was removed."),
    (0x736B0, "utf-8", "システムデータを新規に作成します。よろしいですか？", "Create new System Data. Proceed?"),
    (0x736FC, "utf-8", "データを上書きします。よろしいですか？", "Overwrite existing data?"),
    (0x73740, "utf-8", "空き容量が不足しています。セーブするには空き容量があと %s以上必要です。", "Not enough free space. At least %s more is required to save."),
    (0x737B0, "utf-8", "セーブが完了しました。", "Save complete."),
    (0x737D4, "utf-8", "処理が中断されました。", "Operation canceled."),
]


def patch_eboot_bytes(eboot_data: bytes) -> bytes:
    buf = bytearray(eboot_data)
    for off, enc, orig_txt, en_txt in EBOOT_PATCHES:
        orig_b = orig_txt.encode(enc)
        en_b = en_txt.encode(enc)
        if buf[off : off + len(orig_b)] != orig_b:
            raise ValueError(f"Mismatch at 0x{off:x}: expected {orig_txt!r}")
        if len(en_b) > len(orig_b):
            raise ValueError(
                f"Translation too long at 0x{off:x} ({len(en_b)} > {len(orig_b)}): {en_txt!r}"
            )
        # Write English bytes + null-pad remainder of original string slot
        buf[off : off + len(orig_b)] = en_b.ljust(len(orig_b), b"\x00")

    # Disable Data Install override ("DATA2.DAT" -> "DATA2.OFF") so an unpatched Japanese
    # Data Install on the memory stick (ms0:/PSP/SAVEDATA/NPJH50689INS/DATA2.DAT) cannot
    # override our patched English menu textures in DATA.DAT.
    d2_off = 0x73EE8
    if buf[d2_off : d2_off + 9] == b"DATA2.DAT":
        buf[d2_off : d2_off + 9] = b"DATA2.OFF"
    else:
        raise ValueError(f"Unexpected bytes at 0x{d2_off:x}: {buf[d2_off:d2_off+9]!r}")

    # Tighten fixed-width ASCII advance to 8px in the secondary renderers
    vwf_patches = [
        (0x3A588 + 0xC0, b"\x26\x00\x25\x92", b"\x08\x00\x05\x34"),  # lbu a1, 38(s1) -> ori a1, zero, 8
        (0x3A5BC + 0xC0, b"\x26\x00\x25\x92", b"\x08\x00\x05\x34"),  # lbu a1, 38(s1) -> ori a1, zero, 8
        (0x3C63C + 0xC0, b"\x26\x00\x44\x92", b"\x08\x00\x04\x34"),  # lbu a0, 38(s2) -> ori a0, zero, 8
        (0x3C794 + 0xC0, b"\x26\x00\x11\x92", b"\x08\x00\x11\x34"),  # lbu s1, 38(s0) -> ori s1, zero, 8
        (0x3C92C + 0xC0, b"\x26\x00\x05\x92", b"\x08\x00\x05\x34"),  # lbu a1, 38(s0) -> ori a1, zero, 8
        # Remove extra +2px inflation on spaces/periods/commas in 0x3b9f4 prepass so s1 is exact
        (0x3BC24 + 0xC0, b"\x02\x00\x31\x26", b"\x00\x00\x00\x00"),  # addiu s1, s1, 2 -> nop
        # Normal inter-character gap in 0x3b9f4 prepass: +1px (always preserved!)
        (0x3BC8C + 0xC0, b"\x02\x00\x31\x26", b"\x01\x00\x31\x26"),  # addiu s1, s1, 2 -> addiu s1, s1, 1
    ]
    for vwf_off, orig_insn, new_insn in vwf_patches:
        n = len(orig_insn)
        if buf[vwf_off : vwf_off + n] == orig_insn:
            buf[vwf_off : vwf_off + n] = new_insn
        else:
            raise ValueError(f"Unexpected instruction at 0x{vwf_off:x}: {buf[vwf_off:vwf_off+n].hex()}")

    # Install a TRUE per-character exact pixel-width VWF table (164 bytes covering Shift-JIS
    # 0x8140..0x8197 and 0x824F..0x829A) directly inside the already-relocated 184-byte buffer
    # at 0x74700 (pointed to by 112(s2) via relocated 0x3a758, requiring ZERO new relocations).
    try:
        from tools import patch_menus
    except ImportError:
        import patch_menus

    vwf_tbl = patch_menus.build_carlito_vwf_table(eboot_data)
    assert len(vwf_tbl) == 164
    buf[0x74700 : 0x74700 + len(vwf_tbl)] = vwf_tbl

    # Replace 0x3a950..0x3a99c (only called by 0x3bc50; stops 24 bytes before relocated 0x3a9b4!)
    # with an O(1) exact pixel-width lookup for every ASCII character in Carlito-14 MOJI_00.IMY.
    per_char_lookup = [
        0x8C880070,  # 0x3a950: lw    t0, 112(a0)         ; &vwf_tbl[0] (0x74700)
        0x30A5FFFF,  # 0x3a954: andi  a1, a1, 0xffff
        0x340A8140,  # 0x3a958: ori   t2, zero, 0x8140
        0x00AA4823,  # 0x3a95c: subu  t1, a1, t2          ; a1 - 0x8140
        0x2D2A0058,  # 0x3a960: sltiu t2, t1, 88
        0x11400004,  # 0x3a964: beq   t2, zero, 0x3a978
        0x01095821,  # 0x3a968: addu  t3, t0, t1          ; delay slot
        0x91620000,  # 0x3a96c: lbu   v0, 0(t3)           ; exact width
        0x03E00008,  # 0x3a970: jr    ra
        0x00000000,  # 0x3a974: nop
        0x340A824F,  # 0x3a978: ori   t2, zero, 0x824f
        0x00AA4823,  # 0x3a97c: subu  t1, a1, t2          ; a1 - 0x824f
        0x2D2A004C,  # 0x3a980: sltiu t2, t1, 76
        0x11400004,  # 0x3a984: beq   t2, zero, 0x3a998
        0x01095821,  # 0x3a988: addu  t3, t0, t1          ; delay slot
        0x91620058,  # 0x3a98c: lbu   v0, 88(t3)          ; exact width
        0x03E00008,  # 0x3a990: jr    ra
        0x00000000,  # 0x3a994: nop
        0x03E00008,  # 0x3a998: jr    ra                  ; fallback for JP/symbols
        0x3402000D,  # 0x3a99c: ori   v0, zero, 13
    ]
    if buf[0x3A950 + 0xC0 : 0x3A950 + 0xC0 + 4] != b"\xf0\xff\xbd\x27":
        raise ValueError("Unexpected prologue at 0x3a950")
    for idx, word in enumerate(per_char_lookup):
        off = 0x3A950 + idx * 4 + 0xC0
        buf[off : off + 4] = word.to_bytes(4, "little")

    # At 0x3bc58..0x3bc78 (right after jal 0x3a950), store v0 directly as exact char width
    # and 0 as left-bearing (since every Carlito-14 glyph in MOJI_00.IMY is left-aligned at x=1).
    store_vwf_words = [
        0xA6820000,  # 0x3bc58: sh    v0, 0(s4)
        0xA68000A0,  # 0x3bc5c: sh    zero, 160(s4)
        0x00000000,  # 0x3bc60: nop
        0x00000000,  # 0x3bc64: nop
        0x00000000,  # 0x3bc68: nop
        0x00000000,  # 0x3bc6c: nop
        0x00000000,  # 0x3bc70: nop
        0x00000000,  # 0x3bc74: nop
        0x00000000,  # 0x3bc78: nop
    ]
    if buf[0x3BC58 + 0xC0 : 0x3BC58 + 0xC0 + 4] != b"\x21\x20\x52\x00":
        raise ValueError("Unexpected instruction at 0x3bc58")
    for idx, word in enumerate(store_vwf_words):
        off = 0x3BC58 + idx * 4 + 0xC0
        buf[off : off + 4] = word.to_bytes(4, "little")

    # Replace Japanese full-justification stretching (0x3bcb0..0x3bd08) with anti-collision
    # dynamic horizontal auto-fit:
    # - Inter-character spacing 340(sp) is ALWAYS +1px (NEVER drops to 0px so letters never touch!).
    # - Normal lines (s1 * orig_scale <= (box_w - start_x - 10) * 100): 100% native orig_scale.
    # - Rare extra-long lines: smoothly scale 46(s2) down (clamped at >= 70%) while preserving +1px gap!
    autofit_words = [
        0xA2400090,  # 0x3bcb0: sb    zero, 144(s2)
        0x2508FFF6,  # 0x3bcb4: addiu t0, t0, -10
        0x34070001,  # 0x3bcb8: ori   a3, zero, 1
        0xAFA70154,  # 0x3bcbc: sw    a3, 340(sp)       ; +1px spacing ALWAYS ON
        0x19000049,  # 0x3bcc0: blez  t0, 0x3bde8
        0x8FA50164,  # 0x3bcc4: lw    a1, 356(sp)       ; orig_scale
        0x34060064,  # 0x3bcc8: ori   a2, zero, 100
        0x01060018,  # 0x3bccc: mult  t0, a2            ; usable_w * 100
        0x00004812,  # 0x3bcd0: mflo  t1
        0x02250018,  # 0x3bcd4: mult  s1, a1            ; s1 * orig_scale
        0x00000000,  # 0x3bcd8: nop
        0x00002012,  # 0x3bcdc: mflo  a0
        0x0124202A,  # 0x3bce0: slt   a0, t1, a0        ; usable_w*100 < s1*orig_scale?
        0x10800040,  # 0x3bce4: beq   a0, zero, 0x3bde8 ; fits at 100% native scale!
        0x00000000,  # 0x3bce8: nop
        0x0131001A,  # 0x3bcec: div   t1, s1            ; new_scale = (usable_w * 100) / s1
        0x34060046,  # 0x3bcf0: ori   a2, zero, 70      ; min_scale = 70%
        0x00002012,  # 0x3bcf4: mflo  a0
        0x0086382A,  # 0x3bcf8: slt   a3, a0, a2
        0x54E00001,  # 0x3bcfc: bnel  a3, zero, 0x3bd04
        0x00C02025,  # 0x3bd00: or    a0, a2, zero
        0x10000038,  # 0x3bd04: b     0x3bde8
        0xA644002E,  # 0x3bd08: sh    a0, 46(s2)        ; restored at 0x3c6b0
    ]
    if buf[0x3BCB0 + 0xC0 : 0x3BCB0 + 0xC0 + 4] != b"\x1a\x00\x09\x01":
        raise ValueError("Unexpected instruction at 0x3bcb0")
    for idx, word in enumerate(autofit_words):
        off = 0x3BCB0 + idx * 4 + 0xC0
        buf[off : off + 4] = word.to_bytes(4, "little")

    return bytes(buf)


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    in_p = os.path.join(base, "NPJH50689_EBOOT.BIN")
    with open(in_p, "rb") as f:
        patched = patch_eboot_bytes(f.read())
    print(f"Verified and patched {len(EBOOT_PATCHES)} EBOOT.BIN strings cleanly ({len(patched)} bytes).")
