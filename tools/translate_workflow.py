"""Dynamic workflow to translate all untranslated lines in an archive."""

import glob
import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVE = args.get("archive", "STS1")
BATCH_SIZE = int(args.get("batch_size", 100))
CONCURRENCY = int(args.get("concurrency", 12))
MODEL = args.get("model", "flash")

with open(os.path.join(BASE_DIR, "glossary.json"), "r", encoding="utf-8") as gf:
    GLOSSARY_TEXT = gf.read()

RESULT_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "id": {"type": "integer"},
            "en": {"type": "string"},
        },
        "required": ["id", "en"],
    },
}


def make_prompt(fname: str, chunk: list) -> str:
    items_json = json.dumps(
        [{"id": l["id"], "kind": l["kind"], "jp": l["jp"]} for l in chunk],
        ensure_ascii=False,
    )
    return (
        f"Translate Missing Parts: The Tantei Stories Complete ({ARCHIVE}/{fname}).\n"
        f"Return a JSON array of {{\"id\": int, \"en\": str}} for every item.\n\n"
        f"RULES:\n"
        f"1. Natural, idiomatic English for a detective mystery VN.\n"
        f"2. CRITICAL: For kind=='say', every 'en' string MUST be <= 38 ASCII chars! "
        f"Wrap sentences across consecutive 'say' items naturally.\n"
        f"3. Drop furigana {{kanji/kana}} brackets (use English word only). "
        f"Preserve <co ...>, <fs...>, and % tags.\n"
        f"4. Use half-width ASCII only (no curly quotes, use straight \" and '). "
        f"If jp is blank/whitespace, return \"\".\n\n"
        f"GLOSSARY:\n{GLOSSARY_TEXT}\n\n"
        f"LINES:\n{items_json}"
    )


phase(f"Translate {ARCHIVE}")
json_dir = os.path.join(BASE_DIR, "script_json", ARCHIVE)
files = sorted(glob.glob(os.path.join(json_dir, "*.json")))

total_translated = 0
for fpath in files:
    fname = os.path.basename(fpath)
    with open(fpath, "r", encoding="utf-8") as f:
        data = json.load(f)

    lines = data["lines"]
    todo = [l for l in lines if not l.get("en") and l.get("jp", "").strip()]
    if not todo:
        continue

    chunks = [todo[i : i + BATCH_SIZE] for i in range(0, len(todo), BATCH_SIZE)]
    log(f"{fname}: {len(todo)} lines in {len(chunks)} chunks")

    by_id = {l["id"]: l for l in lines}
    for w_start in range(0, len(chunks), CONCURRENCY):
        wave = chunks[w_start : w_start + CONCURRENCY]
        results = await parallel(
            list(enumerate(wave)),
            lambda item, fn=fname, ws=w_start: agent(
                make_prompt(fn, item[1]),
                schema=RESULT_SCHEMA,
                role=f"TL {fn} #{ws + item[0] + 1}",
                model=MODEL,
            ),
        )
        wave_count = 0
        for res_list in results:
            for entry in res_list:
                lid = entry["id"]
                en = entry["en"]
                if lid in by_id:
                    # Enforce ASCII-safe punctuation and Shift-JIS encodability
                    en = (
                        en.replace("“", '"')
                        .replace("”", '"')
                        .replace("’", "'")
                        .replace("‘", "'")
                        .replace("—", "-")
                        .replace("–", "-")
                        .replace("…", "...")
                    )
                    by_id[lid]["en"] = en
                    wave_count += 1
        with open(fpath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        total_translated += wave_count
        log(f"  {fname}: saved wave {w_start // CONCURRENCY + 1} (+{wave_count} lines)")

print(f"Finished {ARCHIVE}: translated {total_translated} lines.")
