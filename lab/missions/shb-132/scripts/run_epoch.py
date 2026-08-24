"""Chạy 1 epoch train: thả đề × N nhân chứng/model → poll → autograde → phổ verdict.
Usage: python3 run_epoch.py <de.json> <tag> [n_haiku] [n_sonnet]
Tái-chạy-1-lệnh (goal). Kết quả: in phổ + dump JSON vào reports/raw/<tag>.json
"""
import json
import sys
import time
import urllib.request
import os
from collections import Counter
from pathlib import Path

BASE = os.environ.get("CORE_BASE", "http://localhost:8961")
MISSION = "shb-132"
REPO = Path(__file__).resolve().parents[3]
BATCH_SPAWN = 28          # thả tối đa đồng thời
GRADE_BATCH = 8


def post(path: str, data: dict, timeout: int = 1800) -> dict:
    req = urllib.request.Request(BASE + path, json.dumps(data).encode(),
                                 {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())


def get(path: str) -> dict:
    return json.loads(urllib.request.urlopen(BASE + path, timeout=30).read())


def wait_all(sids: list[str], budget_s: int = 2400) -> dict[str, str]:
    t0 = time.time()
    status: dict[str, str] = {}
    while time.time() - t0 < budget_s:
        for sid in sids:
            if status.get(sid) in ("idle", "error"):
                continue
            try:
                status[sid] = get(f"/sessions/{sid}")["status"]
            except Exception:
                status[sid] = "poll_err"
        left = [s for s in sids if status.get(s) not in ("idle", "error")]
        if not left:
            break
        print(f"  ...đang thi {len(left)}/{len(sids)}", flush=True)
        time.sleep(12)
    return status


def main() -> None:
    de_file, tag = sys.argv[1], sys.argv[2]
    n_haiku = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    n_sonnet = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    exam = json.load(open(de_file))
    jobs = [(q["question"], m) for q in exam
            for m in ["haiku"] * n_haiku + ["sonnet"] * n_sonnet]
    print(f"epoch [{tag}]: {len(exam)} câu × ({n_haiku}h+{n_sonnet}s) = {len(jobs)} phiên", flush=True)

    all_sids: list[str] = []
    for i in range(0, len(jobs), BATCH_SPAWN):
        batch = jobs[i:i + BATCH_SPAWN]
        sids = []
        for question, model in batch:
            r = post("/sessions", {"mission": MISSION, "question": question, "model": model,
                                   "author": "orchestrator", "tags": [tag]}, timeout=30)
            sids.append(r["session_id"])
        print(f"đợt {i//BATCH_SPAWN+1}: thả {len(sids)} phiên", flush=True)
        wait_all(sids)
        all_sids += sids

    good = [s for s in all_sids if get(f"/sessions/{s}")["status"] == "idle"]
    errs = [s for s in all_sids if s not in good]
    print(f"thi xong: {len(good)} idle · {len(errs)} lỗi {errs[:5]}", flush=True)

    results = []
    for i in range(0, len(good), GRADE_BATCH):
        r = post(f"/missions/{MISSION}/autograde",
                 {"session_ids": good[i:i + GRADE_BATCH], "dry_run": False, "model": "sonnet"})
        results += r.get("results", [])
        print(f"  chấm +{len(good[i:i+GRADE_BATCH])} → {len(results)}", flush=True)

    verdicts = Counter((x.get("verdict") or "?") for x in results)
    labels = Counter(lb for x in results for lb in (x.get("labels") or []))
    print("PHỔ VERDICT:", dict(verdicts), flush=True)
    print("PHỔ LABEL:", dict(labels.most_common(12)), flush=True)

    raw_dir = REPO / "reports" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    json.dump({"tag": tag, "sessions": all_sids, "errors": errs, "results": results,
               "verdicts": dict(verdicts), "labels": dict(labels)},
              open(raw_dir / f"{tag}.json", "w"), ensure_ascii=False, indent=1)
    print(f"raw → reports/raw/{tag}.json", flush=True)
    for x in results:
        if (x.get("verdict") or "") in ("✗", "fail"):
            print(" ✗", x.get("session_id"), x.get("labels"), "|", str(x.get("reason"))[:100], flush=True)


if __name__ == "__main__":
    main()
