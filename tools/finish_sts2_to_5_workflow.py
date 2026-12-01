"""Finish remaining untranslated lines in STS2, STS3, STS4, and STS5."""

import glob
import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BATCH_SIZE = 100
CONCURRENCY = 10
MODEL = "flash"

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


def make_prompt(arc: str, fname: str, chunk: list) -> str:
    items_json = json.dumps(
        [{"id": l["id"], "kind": l["kind"], "jp": l["jp"]} for l in chunk],
        ensure_ascii=False,
    )
    return (
        f"Translate Missing Parts: The Tantei Stories Complete ({arc}/{fname}).\n"
        f"Return a JSON array of {{\"id\": int, \"en\": str}} for every item.\n\n"
        f"RULES:\n"
        f"1. Natural, idiomatic English for a detective mystery VN.\n"
        f"2. CRITICAL: For kind=='say', every 'en' string MUST be <= 45 ASCII chars!\n"
        f"3. Drop furigana {{kanji/kana}} brackets (use English word only). "
        f"Preserve <co ...>, <fs...>, <w>, and % tags.\n"
        f"4. Use half-width ASCII only (straight \" and ').\n\n"
        f"GLOSSARY:\n{GLOSSARY_TEXT}\n\n"
        f"LINES:\n{items_json}"
    )


all_jobs = []
for arc in ["STS1", "STS2", "STS3", "STS4", "STS5"]:
    for fpath in sorted(glob.glob(os.path.join(BASE_DIR, "script_json", arc, "*.json"))):
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
        todo = [l for l in data["lines"] if not l.get("en") and l.get("jp", "").strip()]
        if todo:
            for i in range(0, len(todo), BATCH_SIZE):
                all_jobs.append((arc, os.path.basename(fpath), fpath, todo[i : i + BATCH_SIZE]))

phase(f"Finish STS2-STS5 ({len(all_jobs)} chunks)")
log(f"Total chunks across STS2-STS5: {len(all_jobs)}")

for w_start in range(0, len(all_jobs), CONCURRENCY):
    wave = all_jobs[w_start : w_start + CONCURRENCY]
    results = await parallel(
        list(enumerate(wave)),
        lambda item, ws=w_start: agent(
            make_prompt(item[1][0], item[1][1], item[1][3]),
            schema=RESULT_SCHEMA,
            role=f"TL {item[1][0]}/{item[1][1]} #{ws + item[0] + 1}",
            model=MODEL,
        ),
    )
    # Group updates by file path
    updates = {}
    for (_, _, fpath, _), res_list in zip(wave, results):
        updates.setdefault(fpath, []).extend(res_list)

    for fpath, res_list in updates.items():
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
        by_id = {l["id"]: l for l in data["lines"]}
        for entry in res_list:
            lid = entry["id"]
            if lid in by_id:
                en = (
                    entry["en"]
                    .replace("“", '"')
                    .replace("”", '"')
                    .replace("’", "'")
                    .replace("‘", "'")
                    .replace("—", "-")
                    .replace("–", "-")
                    .replace("…", "...")
                )
                by_id[lid]["en"] = en
        with open(fpath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    log(f"Wave {w_start // CONCURRENCY + 1}/{(len(all_jobs) + CONCURRENCY - 1) // CONCURRENCY} saved.")

print("Finished STS2-STS5 cleanup!")
