"""Draw a fixed random sample of outputs for MANUAL checking of the verifier.

  python audit.py            # writes out/audit.md (15 PASS + 15 FAIL, seed 19)

Open out/audit.md, read each question + SQL WITHOUT looking at the verdict first, write your own
judgement in the "Người chấm" line (ĐÚNG / SAI), then count how often you agree with the verifier.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from verifier import verify

ROOT = Path(__file__).parent
N_EACH, SEED = 15, 19


def main() -> None:
    rows = [json.loads(line) for line in (ROOT / "out" / "runs.jsonl").open(encoding="utf-8")]
    for r in rows:
        r["verdict"] = verify(r["output"], r["reference_sql"], r["ordered"]).to_dict()
    rng = random.Random(SEED)
    sample = (rng.sample([r for r in rows if r["verdict"]["passed"]], N_EACH)
              + rng.sample([r for r in rows if not r["verdict"]["passed"]], N_EACH))
    rng.shuffle(sample)
    out = ["# Chấm tay verifier", "",
           f"{len(sample)} mẫu ngẫu nhiên (seed {SEED}, {N_EACH} PASS + {N_EACH} FAIL theo verifier) "
           f"trên tổng {len(rows)} output.",
           "Đọc câu hỏi và SQL, tự quyết ĐÚNG/SAI trước khi mở phần verifier. "
           "Có thể chạy SQL trên `data/library_A.db` để kiểm.", ""]
    for i, r in enumerate(sample, 1):
        v = r["verdict"]
        out += [f"## {i}. {r['task_id']} · s{r['sample']} · {r['model']} · L{r['level']} {r['template']}", "",
                f"**Câu hỏi:** {r['question']}", "",
                "```sql", (v["sql"] or r["output"]).strip(), "```", "",
                "- Người chấm (ĐÚNG/SAI + lý do ngắn): ",
                "", "<details><summary>Verifier</summary>", "",
                f"{'PASS' if v['passed'] else 'FAIL ' + v['reason']} {v['detail'][:200]}", "",
                "Tham chiếu:", "```sql", r["reference_sql"], "```", "</details>", ""]
    out += ["## Tổng kết", "", "- Đồng ý với verifier: __ / 30",
            "- Các ca lệch (mẫu số, vì sao): ", ""]
    (ROOT / "out" / "audit.md").write_text("\n".join(out), encoding="utf-8")
    print(f"wrote out/audit.md ({len(sample)} samples)")


if __name__ == "__main__":
    main()
