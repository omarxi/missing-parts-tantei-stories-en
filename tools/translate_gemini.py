"""Standalone resumable Gemini API translator for Missing Parts (PSP).

Usage:
    export GEMINI_API_KEY="your-google-ai-studio-key"
    python3 tools/translate_gemini.py --model gemini-2.5-flash-lite
"""

import argparse
import glob
import json
import os
import sys
import tarfile
import time
import unicodedata
import urllib.error
import urllib.request
from typing import Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT_DIR = os.path.join(BASE_DIR, "script_json")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
GLOSSARY_PATH = os.path.join(BASE_DIR, "glossary.json")


def create_backup(tag: str = "auto") -> str:
    """Save a compressed snapshot of script_json/ under backups/."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(BACKUP_DIR, f"script_json_{tag}_{ts}.tar.gz")
    with tarfile.open(out_path, "w:gz") as tar:
        tar.add(SCRIPT_DIR, arcname="script_json")
    return out_path

ARCHIVES = ["STS1", "STS2", "STS3", "STS4", "STS5", "STS6", "STS7", "STS8", "MAO"]


def load_glossary() -> str:
    with open(GLOSSARY_PATH, "r", encoding="utf-8") as f:
        return f.read()


def clean_en(text: str) -> str:
    return (
        text.replace("“", '"')
        .replace("”", '"')
        .replace("’", "'")
        .replace("‘", "'")
        .replace("—", "-")
        .replace("–", "-")
        .replace("…", "...")
    )


def call_gemini(api_key: str, model: str, prompt: str, max_retries: int = 6, log_fn=None) -> List[Dict]:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )
    gen_cfg = {
        "responseMimeType": "application/json",
        "responseSchema": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "id": {"type": "INTEGER"},
                    "en": {"type": "STRING"},
                },
                "required": ["id", "en"],
            },
        },
    }
    # Disable internal thinking on standard Flash models so batches stay fast & cheap
    if "flash" in model and "lite" not in model:
        gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}

    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": gen_cfg,
    }
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )

    delay = 5.0
    for attempt in range(max_retries):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                res = json.loads(resp.read().decode("utf-8"))
            text = res["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            if e.code in (429, 500, 503):
                msg = f"  [HTTP {e.code}] retrying in {delay:.0f}s..."
                print(msg, file=sys.stderr)
                if log_fn:
                    log_fn(msg)
                time.sleep(delay)
                delay = min(delay * 2, 120.0)
            else:
                raise RuntimeError(f"HTTP {e.code}: {err_body}") from e
        except (urllib.error.URLError, KeyError, json.JSONDecodeError) as e:
            if attempt == max_retries - 1:
                raise
            msg = f"  [Error: {e}] retrying in {delay:.0f}s..."
            print(msg, file=sys.stderr)
            if log_fn:
                log_fn(msg)
            time.sleep(delay)
            delay = min(delay * 2, 60.0)
    raise RuntimeError("Exceeded max retries")


def build_prompt(archive: str, fname: str, chunk: List[Dict], glossary: str) -> str:
    # Normalize half-width katakana to full-width before sending to save tokens & boost accuracy
    items = [
        {
            "id": l["id"],
            "kind": l["kind"],
            "jp": unicodedata.normalize("NFKC", l["jp"]),
        }
        for l in chunk
    ]
    return (
        f"Translate Missing Parts: The Tantei Stories Complete ({archive}/{fname}).\n"
        f"Return a JSON array of {{\"id\": int, \"en\": str}} for every item.\n\n"
        f"RULES:\n"
        f"1. Natural, idiomatic English for a detective mystery visual novel.\n"
        f"2. CRITICAL: For kind=='say', every 'en' string MUST be <= 38 ASCII chars! "
        f"Wrap sentences across consecutive 'say' items naturally.\n"
        f"3. Drop furigana {{kanji/kana}} brackets (use English word only). "
        f"Preserve <co ...>, <fs...>, and % tags.\n"
        f"4. Use half-width ASCII only (straight \" and '). "
        f"If jp is blank/whitespace, return \"\".\n\n"
        f"GLOSSARY:\n{glossary}\n\n"
        f"LINES:\n{json.dumps(items, ensure_ascii=False)}"
    )


def sync_duplicates() -> int:
    synced = 0
    for p in glob.glob(os.path.join(SCRIPT_DIR, "STS1", "*.json")):
        q = p.replace("/STS1/", "/S_DEF/")
        if not os.path.exists(q):
            continue
        with open(p, "r", encoding="utf-8") as f1, open(q, "r", encoding="utf-8") as f2:
            s_data = json.load(f1)
            d_data = json.load(f2)
        s_map = {l["id"]: l for l in s_data["lines"]}
        changed = False
        for l in d_data["lines"]:
            src = s_map.get(l["id"])
            if src and src["jp"] == l["jp"] and src.get("en") and not l.get("en"):
                l["en"] = src["en"]
                synced += 1
                changed = True
        if changed:
            with open(q, "w", encoding="utf-8") as f2:
                json.dump(d_data, f2, ensure_ascii=False, indent=2)

    # Sync STS1.MAO.json -> S_DEF.MAO.json
    mao_src = os.path.join(SCRIPT_DIR, "MAO", "STS1.MAO.json")
    mao_dst = os.path.join(SCRIPT_DIR, "MAO", "S_DEF.MAO.json")
    if os.path.exists(mao_src) and os.path.exists(mao_dst):
        with open(mao_src, "r", encoding="utf-8") as f1, open(mao_dst, "r", encoding="utf-8") as f2:
            s_data = json.load(f1)
            d_data = json.load(f2)
        s_map = {l["id"]: l for l in s_data["lines"]}
        changed = False
        for l in d_data["lines"]:
            src = s_map.get(l["id"])
            if src and src["jp"] == l["jp"] and src.get("en") and not l.get("en"):
                l["en"] = src["en"]
                synced += 1
                changed = True
        if changed:
            with open(mao_dst, "w", encoding="utf-8") as f2:
                json.dump(d_data, f2, ensure_ascii=False, indent=2)

    return synced


def list_models(api_key: str) -> None:
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    for m in data.get("models", []):
        if "generateContent" in m.get("supportedGenerationMethods", []):
            print(m["name"].replace("models/", ""))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--list-models", action="store_true", help="List available models and exit")
    parser.add_argument("--model", default=None, help="Override model for all archives")
    parser.add_argument("--story-model", default="gemini-3.5-flash-lite")
    parser.add_argument("--mao-model", default="gemini-3.5-flash-lite")
    parser.add_argument("--batch-size", type=int, default=200)
    parser.add_argument("--delay", type=float, default=1.0, help="Seconds between requests")
    parser.add_argument("--archives", nargs="*", default=ARCHIVES)
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("ERROR: Set GEMINI_API_KEY environment variable first.", file=sys.stderr)
        sys.exit(1)

    if args.list_models:
        list_models(api_key)
        return

    glossary = load_glossary()
    bk = create_backup("pre_run")
    print(f"Saved safety backup: {bk}")
    total_done = 0

    for archive in args.archives:
        archive_model = args.model or (args.mao_model if archive == "MAO" else args.story_model)
        files = sorted(glob.glob(os.path.join(SCRIPT_DIR, archive, "*.json")))
        archive_changed = False
        for fpath in files:
            fname = os.path.basename(fpath)
            if archive == "MAO" and fname == "S_DEF.MAO.json":
                continue  # duplicate of STS1.MAO.json

            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
            lines = data["lines"]
            todo = [l for l in lines if not l.get("en") and l.get("jp", "").strip()]
            if not todo:
                continue

            by_id = {l["id"]: l for l in lines}
            print(f"[{archive}/{fname}] {len(todo)} lines remaining (model={archive_model})...")

            for i in range(0, len(todo), args.batch_size):
                chunk = todo[i : i + args.batch_size]
                chunk_ids = {l["id"] for l in chunk}
                prompt = build_prompt(archive, fname, chunk, glossary)
                try:
                    res_list = call_gemini(api_key, archive_model, prompt)
                except RuntimeError as e:
                    if "HTTP 404" in str(e) and archive_model != args.story_model:
                        print(f"  [{archive_model} unavailable, falling back to {args.story_model}]")
                        archive_model = args.story_model
                        res_list = call_gemini(api_key, archive_model, prompt)
                    else:
                        raise
                saved = 0
                for entry in res_list:
                    lid = entry["id"]
                    en = clean_en(entry["en"]).strip()
                    if lid in chunk_ids and lid in by_id and en:
                        by_id[lid]["en"] = en
                        saved += 1
                        archive_changed = True
                with open(fpath, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                total_done += saved
                print(f"  Batch {i // args.batch_size + 1}: +{saved} lines (total +{total_done})")
                if args.delay > 0:
                    time.sleep(args.delay)
        if archive_changed:
            bk_arc = create_backup(archive)
            print(f"Saved archive backup: {bk_arc}")

    synced = sync_duplicates()
    print(f"Finished! Translated {total_done} lines, synced {synced} duplicate S_DEF lines.")


if __name__ == "__main__":
    main()
