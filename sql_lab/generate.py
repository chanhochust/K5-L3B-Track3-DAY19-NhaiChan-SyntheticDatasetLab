"""Run a local model (Ollama) k times per task, verify every output, append to out/runs.jsonl.

Every raw output is kept (PASS and FAIL), so the pool can be re-verified later with a
patched verifier (python report.py --reverify). Re-running skips (model, task, sample) already done.

Example:
  python generate.py --model qwen2.5-coder:3b --tasks 56 --k 4
  python generate.py --model qwen2.5-coder:3b --tasks 10 --k 4   # pilot: measure pass rate first
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.request
from pathlib import Path

from library_db import SCHEMA
from tasks import make_tasks
from verifier import verify

OUT = Path(__file__).parent / "out"
RUNS = OUT / "runs.jsonl"
OLLAMA_URL = "http://localhost:11434/api/chat"

SYSTEM = "Bạn là trợ lý viết SQL cho SQLite."
PROMPT = """Cơ sở dữ liệu SQLite của một thư viện có schema:

{schema}
Câu hỏi: {question}

Trả lời bằng đúng MỘT câu lệnh SELECT của SQLite, đặt trong một khối ```sql ... ```. Không giải thích."""


def build_prompt(question: str) -> str:
    return PROMPT.format(schema=SCHEMA, question=question)


def call_ollama(model: str, prompt: str, seed: int, temperature: float, timeout: float = 120) -> dict:
    body = {"model": model, "stream": False,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
            "options": {"temperature": temperature, "seed": seed, "num_predict": 400}}
    req = urllib.request.Request(OLLAMA_URL, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def done_keys() -> set:
    if not RUNS.exists():
        return set()
    with RUNS.open(encoding="utf-8") as f:
        return {(r["model"], r["task_id"], r["sample"]) for r in map(json.loads, f)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen2.5-coder:3b")
    ap.add_argument("--tasks", type=int, default=56, help="task seeds 0..N-1")
    ap.add_argument("--k", type=int, default=4, help="samples per task")
    ap.add_argument("--temperature", type=float, default=0.8)
    args = ap.parse_args()

    tasks, skipped = make_tasks(range(args.tasks))
    if skipped:
        print(f"skipped seeds (no acceptable task): {skipped}")
    OUT.mkdir(exist_ok=True)
    done = done_keys()
    todo = [(t, s) for t in tasks for s in range(args.k) if (args.model, t.task_id, s) not in done]
    print(f"{len(tasks)} tasks x k={args.k}: {len(todo)} runs to do ({len(done)} already in {RUNS.name})")

    t0 = time.time()
    with RUNS.open("a", encoding="utf-8") as f:
        for i, (task, s) in enumerate(todo, 1):
            prompt = build_prompt(task.question)
            try:
                resp = call_ollama(args.model, prompt, seed=s, temperature=args.temperature)
                output, err = resp["message"]["content"], None
                tokens = resp.get("eval_count")
            except Exception as e:  # record infra failures instead of silently dropping them
                output, err, tokens = "", f"{type(e).__name__}: {e}", None
            v = verify(output, task.reference_sql, task.ordered)
            rec = {"model": args.model, "temperature": args.temperature, "task_id": task.task_id,
                   "sample": s, "template": task.template, "level": task.level,
                   "question": task.question, "reference_sql": task.reference_sql,
                   "ordered": task.ordered, "prompt": prompt, "output": output,
                   "call_error": err, "eval_tokens": tokens, "verdict": v.to_dict(),
                   "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            mark = "PASS" if v.passed else f"FAIL {v.reason}"
            print(f"[{i}/{len(todo)}] {task.task_id} L{task.level} s{s} {mark}", flush=True)
    print(f"done in {time.time() - t0:.0f}s -> {RUNS}")


if __name__ == "__main__":
    main()
