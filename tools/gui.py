"""Tkinter GUI for Missing Parts: The Tantei Stories Complete translation."""

import glob
import json
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk
from typing import Dict, Tuple

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS_DIR)

import build_patch
import translate_gemini as tg

ARCHIVES = ["STS1", "STS2", "STS3", "STS4", "STS5", "STS6", "STS7", "STS8", "MAO"]


def count_archive(archive: str) -> Tuple[int, int]:
    total = 0
    done = 0
    for p in glob.glob(os.path.join(tg.SCRIPT_DIR, archive, "*.json")):
        if archive == "MAO" and os.path.basename(p) == "S_DEF.MAO.json":
            continue
        with open(p, "r", encoding="utf-8") as f:
            lines = json.load(f)["lines"]
        for l in lines:
            if not l.get("jp", "").strip():
                continue
            total += 1
            if l.get("en"):
                done += 1
    return done, total


class TranslatorGUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Missing Parts Complete — Fan Translation Tool")
        self.geometry("760x640")
        self.minsize(680, 560)

        self.log_q: queue.Queue = queue.Queue()
        self.stop_flag = threading.Event()
        self.worker: threading.Thread | None = None

        self.vars_progress: Dict[str, Tuple[ttk.Progressbar, tk.StringVar]] = {}
        self.total_var = tk.StringVar(value="Calculating...")

        self._build_ui()
        self.refresh_stats()
        self.after(150, self._poll_queue)

    def _build_ui(self) -> None:
        pad = {"padx": 10, "pady": 6}

        # Config frame
        cfg = ttk.LabelFrame(self, text="API & Settings", padding=10)
        cfg.pack(fill="x", **pad)

        ttk.Label(cfg, text="Gemini API Key:").grid(row=0, column=0, sticky="w")
        self.key_var = tk.StringVar(value=os.environ.get("GEMINI_API_KEY", ""))
        ttk.Entry(cfg, textvariable=self.key_var, show="*", width=48).grid(
            row=0, column=1, columnspan=3, sticky="ew", padx=(6, 0)
        )

        models = [
            "gemini-3.5-flash-lite",
            "gemini-3.1-flash-lite",
            "gemini-flash-lite-latest",
            "gemini-3.5-flash",
            "gemini-3.6-flash",
            "gemini-3.7-flash",
            "gemini-3.8-flash",
        ]
        ttk.Label(cfg, text="Story Model:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.story_model_var = tk.StringVar(value="gemini-3.5-flash-lite")
        ttk.Combobox(cfg, textvariable=self.story_model_var, values=models, width=24).grid(
            row=1, column=1, sticky="w", padx=(6, 12), pady=(6, 0)
        )

        ttk.Label(cfg, text="Mail (MAO) Model:").grid(row=1, column=2, sticky="w", pady=(6, 0))
        self.mao_model_var = tk.StringVar(value="gemini-3.5-flash-lite")
        ttk.Combobox(cfg, textvariable=self.mao_model_var, values=models, width=24).grid(
            row=1, column=3, sticky="w", padx=(6, 0), pady=(6, 0)
        )

        ttk.Label(cfg, text="Batch Size:").grid(row=2, column=0, sticky="w", pady=(6, 0))
        self.batch_var = tk.StringVar(value="200")
        ttk.Entry(cfg, textvariable=self.batch_var, width=10).grid(
            row=2, column=1, sticky="w", padx=(6, 0), pady=(6, 0)
        )

        ttk.Label(cfg, text="Delay (sec):").grid(row=2, column=2, sticky="w", pady=(6, 0))
        self.delay_var = tk.StringVar(value="1.0")
        ttk.Entry(cfg, textvariable=self.delay_var, width=10).grid(
            row=2, column=3, sticky="w", padx=(6, 0), pady=(6, 0)
        )
        cfg.columnconfigure(1, weight=1)

        # Progress frame
        prog = ttk.LabelFrame(self, text="Translation Progress", padding=10)
        prog.pack(fill="x", **pad)

        ttk.Label(prog, textvariable=self.total_var, font=("TkDefaultFont", 10, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 6)
        )
        self.total_bar = ttk.Progressbar(prog, length=400, mode="determinate")
        self.total_bar.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(0, 8))

        for idx, arc in enumerate(ARCHIVES):
            r = idx + 2
            ttk.Label(prog, text=arc, width=8).grid(row=r, column=0, sticky="w", pady=1)
            bar = ttk.Progressbar(prog, length=380, mode="determinate")
            bar.grid(row=r, column=1, sticky="ew", padx=(4, 8), pady=1)
            lbl_var = tk.StringVar(value="0 / 0")
            ttk.Label(prog, textvariable=lbl_var, width=18, anchor="e").grid(
                row=r, column=2, sticky="e", pady=1
            )
            self.vars_progress[arc] = (bar, lbl_var)
        prog.columnconfigure(1, weight=1)

        # Buttons
        btns = ttk.Frame(self)
        btns.pack(fill="x", **pad)
        self.start_btn = ttk.Button(btns, text="Start Translation", command=self.start_translation)
        self.start_btn.pack(side="left", padx=(0, 6))
        self.stop_btn = ttk.Button(btns, text="Stop", command=self.stop_translation, state="disabled")
        self.stop_btn.pack(side="left", padx=(0, 6))
        self.iso_btn = ttk.Button(btns, text="Build Patched ISO", command=self.start_iso_build)
        self.iso_btn.pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="Refresh", command=self.refresh_stats).pack(side="right")

        # Log box
        log_frame = ttk.LabelFrame(self, text="Log", padding=6)
        log_frame.pack(fill="both", expand=True, **pad)
        self.log_text = tk.Text(log_frame, height=10, wrap="word", state="disabled")
        scroll = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def log(self, msg: str) -> None:
        self.log_q.put(("log", msg))

    def refresh_stats(self) -> None:
        grand_done = 0
        grand_total = 0
        for arc in ARCHIVES:
            done, total = count_archive(arc)
            grand_done += done
            grand_total += total
            bar, lbl_var = self.vars_progress[arc]
            pct = (done * 100.0 / total) if total else 100.0
            bar["maximum"] = max(total, 1)
            bar["value"] = done
            lbl_var.set(f"{done:,} / {total:,} ({pct:.1f}%)")
        gpct = (grand_done * 100.0 / grand_total) if grand_total else 100.0
        self.total_bar["maximum"] = max(grand_total, 1)
        self.total_bar["value"] = grand_done
        self.total_var.set(f"Overall: {grand_done:,} / {grand_total:,} lines ({gpct:.1f}%)")

    def _poll_queue(self) -> None:
        while not self.log_q.empty():
            kind, payload = self.log_q.get_nowait()
            if kind == "log":
                self.log_text.configure(state="normal")
                self.log_text.insert("end", payload + "\n")
                self.log_text.see("end")
                self.log_text.configure(state="disabled")
            elif kind == "refresh":
                self.refresh_stats()
            elif kind == "done":
                self.start_btn.configure(state="normal")
                self.iso_btn.configure(state="normal")
                self.stop_btn.configure(state="disabled")
                self.refresh_stats()
        self.after(200, self._poll_queue)

    def start_translation(self) -> None:
        key = self.key_var.get().strip()
        if not key:
            self.log("ERROR: Please paste your Gemini API Key first.")
            return
        try:
            batch_size = int(self.batch_var.get())
            delay = float(self.delay_var.get())
        except ValueError:
            self.log("ERROR: Invalid Batch Size or Delay.")
            return

        self.stop_flag.clear()
        self.start_btn.configure(state="disabled")
        self.iso_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.worker = threading.Thread(
            target=self._run_translation,
            args=(key, self.story_model_var.get().strip(), self.mao_model_var.get().strip(), batch_size, delay),
            daemon=True,
        )
        self.worker.start()

    def stop_translation(self) -> None:
        self.stop_flag.set()
        self.log("Stopping after current batch finishes...")
        self.stop_btn.configure(state="disabled")

    def _run_translation(self, api_key: str, story_model: str, mao_model: str, batch_size: int, delay: float) -> None:
        try:
            glossary = tg.load_glossary()
            bk = tg.create_backup("pre_run")
            self.log(f"Saved safety backup: {os.path.basename(bk)}")
            for arc in ARCHIVES:
                if self.stop_flag.is_set():
                    break
                model = mao_model if arc == "MAO" else story_model
                files = sorted(glob.glob(os.path.join(tg.SCRIPT_DIR, arc, "*.json")))
                arc_changed = False
                for fpath in files:
                    if self.stop_flag.is_set():
                        break
                    fname = os.path.basename(fpath)
                    if arc == "MAO" and fname == "S_DEF.MAO.json":
                        continue
                    with open(fpath, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    lines = data["lines"]
                    todo = [l for l in lines if not l.get("en") and l.get("jp", "").strip()]
                    if not todo:
                        continue
                    by_id = {l["id"]: l for l in lines}
                    self.log(f"[{arc}/{fname}] {len(todo)} lines left (model={model})")
                    for i in range(0, len(todo), batch_size):
                        if self.stop_flag.is_set():
                            break
                        chunk = todo[i : i + batch_size]
                        chunk_ids = {l["id"] for l in chunk}
                        prompt = tg.build_prompt(arc, fname, chunk, glossary)
                        res_list = tg.call_gemini(api_key, model, prompt, log_fn=self.log)
                        saved = 0
                        for entry in res_list:
                            lid = entry["id"]
                            en = tg.clean_en(entry["en"]).strip()
                            if lid in chunk_ids and lid in by_id and en:
                                by_id[lid]["en"] = en
                                saved += 1
                                arc_changed = True
                        with open(fpath, "w", encoding="utf-8") as f:
                            json.dump(data, f, ensure_ascii=False, indent=2)
                        self.log(f"  {fname}: +{saved} lines")
                        self.log_q.put(("refresh", None))
                        if delay > 0 and not self.stop_flag.is_set():
                            time.sleep(delay)
                if arc_changed and not self.stop_flag.is_set():
                    bk_arc = tg.create_backup(arc)
                    self.log(f"Saved archive backup: {os.path.basename(bk_arc)}")
            synced = tg.sync_duplicates()
            self.log(f"Done! Synced {synced} duplicate S_DEF lines.")
        except Exception as e:
            self.log(f"ERROR: {e}")
        finally:
            self.log_q.put(("done", None))

    def start_iso_build(self) -> None:
        self.start_btn.configure(state="disabled")
        self.iso_btn.configure(state="disabled")
        self.log("Syncing duplicates & building Missing_Parts_EN.iso...")
        threading.Thread(target=self._run_iso_build, daemon=True).start()

    def _run_iso_build(self) -> None:
        try:
            synced = tg.sync_duplicates()
            if synced:
                self.log(f"Synced {synced} duplicate S_DEF lines.")
            build_patch.main()
            self.log(f"Patched ISO ready: {build_patch.OUT_ISO}")
        except Exception as e:
            self.log(f"Build ERROR: {e}")
        finally:
            self.log_q.put(("done", None))


if __name__ == "__main__":
    app = TranslatorGUI()
    app.mainloop()
