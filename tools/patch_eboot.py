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
        # Reduce normal inter-character padding in 0x3b9f4 prepass from +2px to +1px
        # (long lines still auto-compress down to +0px without overlapping).
        (0x3BC8C + 0xC0, b"\x02\x00\x31\x26", b"\x01\x00\x31\x26"),  # addiu s1, s1, 2 -> addiu s1, s1, 1
    ]
    for vwf_off, orig_insn, new_insn in vwf_patches:
        n = len(orig_insn)
        if buf[vwf_off : vwf_off + n] == orig_insn:
            buf[vwf_off : vwf_off + n] = new_insn
        else:
            raise ValueError(f"Unexpected instruction at 0x{vwf_off:x}: {buf[vwf_off:vwf_off+n].hex()}")

    # Tune the game's native 9-class proportional VWF width & left-bearing initializer
    # at 0x3a6f4..0x3a844 (preserves all 18 relocated lui/addiu pointer instructions untouched):
    #   Class 0 (M,W,?,default): W=12, LB=1 | Class 1 (■―＿): W=15, LB=0
    #   Class 2 (0-9,A-Z,m,w):   W=11, LB=2 | Class 3 (a-z):  W=7,  LB=4
    #   Class 4 ((,[):           W=6,  LB=8 | Class 5 (),",'):W=4,  LB=1
    #   Class 6 (I,i,l,j,!,:):   W=4,  LB=5 | Class 7 (sp.,): W=4,  LB=0
    #   Class 8 (‘):             W=4,  LB=1 | Class 9:        W=0,  LB=0
    class_vwf_words = {
        0x3A6F4: 0x340A000C, 0x3A6F8: 0x34090001, 0x3A6FC: 0x00000000,
        0x3A700: 0x00000000, 0x3A704: 0x00000000, 0x3A708: 0xA08A0053,
        0x3A710: 0xA089005D, 0x3A71C: 0x3405000F, 0x3A720: 0xA0850054,
        0x3A728: 0xA080005E, 0x3A730: 0x3403000B, 0x3A734: 0x34080002,
        0x3A73C: 0x00000000, 0x3A740: 0x00000000, 0x3A744: 0x00000000,
        0x3A748: 0xA0830055, 0x3A74C: 0xA088005F, 0x3A754: 0x34060007,
        0x3A75C: 0x34080004, 0x3A764: 0x00000000, 0x3A768: 0x00000000,
        0x3A76C: 0x00000000, 0x3A770: 0x00000000, 0x3A774: 0xA0860056,
        0x3A778: 0x00000000, 0x3A77C: 0x00000000, 0x3A780: 0xA0880060,
        0x3A790: 0x34060006, 0x3A794: 0x34070004, 0x3A798: 0x34090001,
        0x3A79C: 0x00000000, 0x3A7A4: 0xA0860057, 0x3A7B0: 0xA0870058,
        0x3A7B8: 0xA0890062, 0x3A7C4: 0xA0870059, 0x3A7D4: 0x00000000,
        0x3A7DC: 0x00000000, 0x3A7E0: 0xA0800064, 0x3A7E8: 0x00000000,
        0x3A7F0: 0x00000000, 0x3A7F4: 0xA087005B, 0x3A7F8: 0xA0890065,
        0x3A808: 0xA080005C, 0x3A80C: 0xA0800066, 0x3A814: 0x34060008,
        0x3A818: 0x34050005, 0x3A81C: 0x00000000, 0x3A820: 0x00000000,
        0x3A824: 0xA0860061, 0x3A828: 0x00000000, 0x3A82C: 0x00000000,
        0x3A830: 0x00000000, 0x3A834: 0x00000000, 0x3A838: 0xA0850063,
        0x3A83C: 0x00000000, 0x3A844: 0xA087005A,
    }
    if buf[0x3A6F4 + 0xC0 : 0x3A6F4 + 0xC0 + 4] != b"\x21\x30\xa5\x00":
        raise ValueError("Unexpected prologue at 0x3a6f4")
    for va, word in class_vwf_words.items():
        buf[va + 0xC0 : va + 0xC0 + 4] = word.to_bytes(4, "little")

    # Replace Japanese full-justification stretching (0x3bcb0..0x3bd24) with clean English
    # spacing + dynamic horizontal auto-fit:
    # - Normal lines (s1 * orig_scale <= (box_w - start_x - 12) * 100): +1px spacing, orig scale
    # - Long lines (fp * orig_scale <= usable_w * 100): +0px spacing, orig scale
    # - Ultra-long lines: +0px spacing, scale 46(s2) down smoothly (min 55%); restored at 0x3c6b0
    autofit_words = [
        0xA2400090, 0x2508FFF4, 0x1900004B, 0xAFA00154,
        0x8FA50164, 0x34060064, 0x01060018, 0x34070001,
        0x00004812, 0x02250018, 0x00000000, 0x00002012,
        0x0124202A, 0x10800040, 0xAFA70154, 0xAFA00154,
        0x03C50018, 0x00000000, 0x00002012, 0x0124202A,
        0x10800039, 0x00000000, 0x013E001A, 0x34060037,
        0x00002012, 0x0086382A, 0x54E00001, 0x00C02025,
        0x10000031, 0xA644002E,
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
