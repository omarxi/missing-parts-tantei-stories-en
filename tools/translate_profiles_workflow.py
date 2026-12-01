"""Translate all 259 character profile strings in profiles.json."""

import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILES_PATH = os.path.join(BASE_DIR, "profiles.json")

with open(os.path.join(BASE_DIR, "glossary.json"), "r", encoding="utf-8") as gf:
    GLOSSARY_TEXT = gf.read()

with open(PROFILES_PATH, "r", encoding="utf-8") as f:
    items = json.load(f)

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

todo = [it for it in items if not it.get("en")]
chunks = [todo[i : i + 90] for i in range(0, len(todo), 90)]

phase(f"Translate {len(todo)} Character Profiles")
results = await parallel(
    list(enumerate(chunks)),
    lambda item: agent(
        (
            "Translate these Missing Parts character profile entries into natural English.\n"
            "RULES:\n"
            "1. Each 'en' MUST be <= 'max_bytes' ASCII bytes!\n"
            "2. Drop furigana {kanji/kana} brackets and full-width spaces (use normal spaces).\n"
            "3. Preserve <br> tags where appropriate (or use 1-2 <br> tags so it fits cleanly).\n"
            "4. Use straight ASCII quotes \" and ' only.\n\n"
            f"GLOSSARY:\n{GLOSSARY_TEXT}\n\n"
            f"PROFILES:\n{json.dumps(item[1], ensure_ascii=False)}"
        ),
        schema=RESULT_SCHEMA,
        role=f"Profiles #{item[0] + 1}",
        model="flash",
    ),
)

by_id = {it["id"]: it for it in items}
for res_list in results:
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
            mb = by_id[lid]["max_bytes"]
            if len(en.encode("shift_jis", errors="replace")) > mb:
                en = en[:mb]
            by_id[lid]["en"] = en

with open(PROFILES_PATH, "w", encoding="utf-8") as f:
    json.dump(items, f, ensure_ascii=False, indent=2)
print(f"Translated {len(todo)} profiles.")
